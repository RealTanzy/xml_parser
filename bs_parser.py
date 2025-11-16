"""
SVG Parser with Proper Transform Matrix Handling
Fixes the coordinate space mismatch by applying all parent transformations
"""

from bs4 import BeautifulSoup
import re
from typing import Dict, List, Tuple
import math


class BeautifulSoupSVGParser:
    """Parser with proper SVG coordinate transformation handling."""
    
    def __init__(self):
        """Initialize the parser."""
        pass
    
    def parse_svg(self, svg_content: str) -> Tuple[Dict[str, Dict], List[Dict]]:
        """
        Parse SVG content with proper transform matrix handling.
        
        Args:
            svg_content: String content of the SVG file
            
        Returns:
            Tuple of (nodes_dict, connections_list)
        """
        soup = BeautifulSoup(svg_content, 'lxml-xml')
        
        print("🔍 Parsing SVG with transform matrix handling...")
        
        # Extract line labels (signal names in angle brackets)
        line_labels = self._extract_line_labels(soup)
        print(f"   ✅ Found {len(line_labels)} line labels (signal names)")
        
        # Extract text nodes with absolute coordinates (ports and intermediate blocks)
        nodes, orphaned_signals = self._extract_text_nodes_with_transforms(soup)
        print(f"   ✅ Found {len(nodes)} nodes (ports + blocks)")
        
        # Extract shape-based blocks (boxes without text labels)
        shape_nodes = self._extract_shape_blocks(soup)
        nodes.update(shape_nodes)
        if shape_nodes:
            print(f"   ✅ Found {len(shape_nodes)} shape blocks (unlabeled boxes)")
        
        # Extract polyline connections with absolute coordinates
        polylines = self._extract_polylines_with_transforms(soup)
        print(f"   ✅ Found {len(polylines)} polylines")
        
        # Debug: Show coordinate ranges
        self._debug_coordinate_ranges(nodes, polylines)
        
        # Match polylines to nodes (use 2000px radius for orphaned signals)
        connections = self._match_polylines_to_nodes(polylines, nodes, orphaned_signals)
        print(f"   ✅ Matched {len(connections)} direct connections")
        
        # Post-process: Redirect isolated INPUT nodes to their connected port replicas
        connections = self._redirect_isolated_signals(nodes, connections)
        print(f"   ✅ After redirecting isolated signals: {len(connections)} connections")
        
        # Add horizontal lane connections: INPUT signals → nearest blocks in same Y-range
        connections = self._add_horizontal_lane_connections(nodes, connections)
        print(f"   ✅ After adding lane connections: {len(connections)} connections")
        
        # Return RAW connections - let the LineFollower do the tracing
        # This allows proper BFS path finding through intermediate nodes
        return nodes, connections
    
    def _parse_transform(self, transform_str: str) -> List[float]:
        """
        Parse SVG transform attribute into a transformation matrix.
        
        Args:
            transform_str: Transform attribute value (e.g., "matrix(1,0,0,1,260,352)")
            
        Returns:
            List of [a, b, c, d, e, f] representing the transformation matrix
            Default identity matrix: [1, 0, 0, 1, 0, 0]
        """
        if not transform_str:
            return [1, 0, 0, 1, 0, 0]
        
        # Parse matrix(a,b,c,d,e,f)
        matrix_match = re.search(r'matrix\(([-\d.,\s]+)\)', transform_str)
        if matrix_match:
            values = [float(x.strip()) for x in matrix_match.group(1).split(',')]
            if len(values) == 6:
                return values
        
        # Parse translate(x,y) or translate(x)
        translate_match = re.search(r'translate\(([-\d.,\s]+)\)', transform_str)
        if translate_match:
            values = [float(x.strip()) for x in translate_match.group(1).split(',')]
            if len(values) == 2:
                return [1, 0, 0, 1, values[0], values[1]]
            elif len(values) == 1:
                return [1, 0, 0, 1, values[0], 0]
        
        # Parse scale(s) or scale(sx,sy)
        scale_match = re.search(r'scale\(([-\d.,\s]+)\)', transform_str)
        if scale_match:
            values = [float(x.strip()) for x in scale_match.group(1).split(',')]
            if len(values) == 2:
                return [values[0], 0, 0, values[1], 0, 0]
            elif len(values) == 1:
                return [values[0], 0, 0, values[0], 0, 0]
        
        # Default: identity matrix
        return [1, 0, 0, 1, 0, 0]
    
    def _multiply_transforms(self, m1: List[float], m2: List[float]) -> List[float]:
        """
        Multiply two transformation matrices.
        
        Matrix multiplication for SVG transforms:
        [a1 c1 e1]   [a2 c2 e2]   [a1*a2+c1*b2  a1*c2+c1*d2  a1*e2+c1*f2+e1]
        [b1 d1 f1] × [b2 d2 f2] = [b1*a2+d1*b2  b1*c2+d1*d2  b1*e2+d1*f2+f1]
        [0  0  1 ]   [0  0  1 ]   [0            0            1              ]
        
        Args:
            m1, m2: Transformation matrices as [a, b, c, d, e, f]
            
        Returns:
            Combined transformation matrix
        """
        a1, b1, c1, d1, e1, f1 = m1
        a2, b2, c2, d2, e2, f2 = m2
        
        return [
            a1 * a2 + c1 * b2,  # a
            b1 * a2 + d1 * b2,  # b
            a1 * c2 + c1 * d2,  # c
            b1 * c2 + d1 * d2,  # d
            a1 * e2 + c1 * f2 + e1,  # e
            b1 * e2 + d1 * f2 + f1   # f
        ]
    
    def _get_absolute_transform(self, element) -> List[float]:
        """
        Get the accumulated transformation matrix by walking up parent elements.
        
        Args:
            element: BeautifulSoup element
            
        Returns:
            Accumulated transformation matrix [a, b, c, d, e, f]
        """
        transforms = []
        current = element
        
        # Walk up the parent tree
        while current:
            transform_str = current.get('transform')
            if transform_str:
                matrix = self._parse_transform(transform_str)
                transforms.append(matrix)
            current = current.parent
            
            # Stop at svg root
            if current and current.name == 'svg':
                break
        
        # Apply transforms from root to element (reverse order)
        transforms.reverse()
        
        # Start with identity matrix
        result = [1, 0, 0, 1, 0, 0]
        for matrix in transforms:
            result = self._multiply_transforms(result, matrix)
        
        return result
    
    def _extract_line_labels(self, soup: BeautifulSoup) -> Dict[str, Dict]:
        """
        Extract line labels (text in angle brackets like <CmmMod_StChrngTyp>).
        These represent signal names on connection lines.
        
        Args:
            soup: BeautifulSoup parsed SVG
            
        Returns:
            Dictionary of line labels with positions
        """
        labels = {}
        
        for text_elem in soup.find_all('text'):
            text_content = text_elem.get_text(strip=True)
            
            # Only angle bracket text
            if not (text_content.startswith('<') and text_content.endswith('>')):
                continue
            
            # Extract signal name
            signal_name = text_content.strip('<>')
            
            # Get position
            x = float(text_elem.get('x', 0))
            y = float(text_elem.get('y', 0))
            
            transform_matrix = self._get_absolute_transform(text_elem)
            x_abs, y_abs = self._apply_transform_to_point(x, y, transform_matrix)
            
            labels[f"label_{len(labels)}"] = {
                'signal_name': signal_name,
                'x': x_abs,
                'y': y_abs
            }
        
        return labels
    
    def _apply_transform_to_point(self, x: float, y: float, matrix: List[float]) -> Tuple[float, float]:
        """
        Apply transformation matrix to a point.
        
        Formula:
        x_new = a*x + c*y + e
        y_new = b*x + d*y + f
        
        Args:
            x, y: Original coordinates
            matrix: Transformation matrix [a, b, c, d, e, f]
            
        Returns:
            Transformed (x, y) coordinates
        """
        a, b, c, d, e, f = matrix
        x_new = a * x + c * y + e
        y_new = b * x + d * y + f
        return x_new, y_new
    
    def _extract_text_nodes_with_transforms(self, soup: BeautifulSoup) -> Tuple[Dict[str, Dict], List[str]]:
        """
        Extract text elements with IMPROVED STRATEGY for maximum polyline matching:
        
        1. Extract INPUT PORTS (single digits: "4") with exact positions for polyline matching
        2. Extract OUTPUT SIGNALS (CmmRtm_*) with positions
        3. Extract INPUT SIGNAL NAMES (angle brackets: <CmmSigOnebox_StDcCntctr>)
        4. Associate signal names with nearest ports
        5. Create DUAL node types:
           - PORT nodes at exact port positions (for polyline matching)
           - SIGNAL nodes with signal names referencing their ports
        
        This allows polylines to match to physical port positions while reporting uses signal names.
        
        Args:
            soup: BeautifulSoup parsed SVG
            
        Returns:
            Tuple of (nodes dict, list of orphaned signal node IDs)
        """
        all_text_elements = []
        
        # First pass: Extract ALL text with positions
        for text_elem in soup.find_all('text'):
            text_content = text_elem.get_text(strip=True)
            if not text_content or len(text_content) < 1:
                continue
            
            x = float(text_elem.get('x', 0))
            y = float(text_elem.get('y', 0))
            transform_matrix = self._get_absolute_transform(text_elem)
            x_abs, y_abs = self._apply_transform_to_point(x, y, transform_matrix)
            
            all_text_elements.append({
                'text': text_content,
                'x': x_abs,
                'y': y_abs,
                'elem': text_elem
            })
        
        nodes = {}
        port_to_signal = {}  # Map port IDs to signal names
        
        # Second pass: Extract ports and signals
        input_ports = []
        input_signals = []
        output_signals = []
        
        for elem in all_text_elements:
            text = elem['text']
            clean = text.strip('<>()/ ')
            
            # INPUT PORTS: single digit numbers ON THE LEFT EDGE ONLY (x < 80)
            # These are the true input ports (circles 1-7 on diagram left)
            # Numbers inside blocks (x >= 80) are block connection pins, not inputs
            if clean.isdigit() and len(clean) == 1 and '/' not in text and elem['x'] < 80:
                input_ports.append(elem)
            
            # INPUT SIGNAL NAMES: Multiple patterns
            # 1. Angle brackets: <SignalName>
            elif text.startswith('<') and text.endswith('>'):
                signal_name = text.strip('<>')
                input_signals.append({'name': signal_name, 'x': elem['x'], 'y': elem['y']})
            
            # 2. Mixed case with underscores (CmmSig, CmmMod, CmmUsrIf patterns)
            elif (len(text) > 5 and 
                  '_' in text and
                  not text.startswith('CmmRtm_') and  # Not output
                  any(c.isupper() for c in text) and
                  any(c.islower() for c in text) and
                  not text.startswith('<')):
                # Check if it looks like an input signal
                if any(pattern in text for pattern in ['CmmSig', 'CmmMod', 'CmmUsrIf', 'Sig_', 'Mod_', 'UsrIf_']):
                    input_signals.append({'name': text, 'x': elem['x'], 'y': elem['y']})
            
            # OUTPUT SIGNALS: CmmRtm_ prefix (long text)
            elif ('CmmRtm_' in text and 
                  len(text) > 10 and
                  not text.startswith('<')):
                output_signals.append({'name': text, 'x': elem['x'], 'y': elem['y']})
        
        print(f"   Found {len(input_ports)} input ports, {len(input_signals)} input signals, {len(output_signals)} output signals")
        
        # Third pass: Associate INPUT signal names with nearest ports
        # Use 300px radius - original optimal configuration
        signal_to_ports = {}  # Map signal name to list of port positions
        unnamed_port_nodes = []  # Separate unnamed ports
        matched_signals = set()  # Track which signals were matched to ports
        
        for port_elem in input_ports:
            port_x = port_elem['x']
            port_y = port_elem['y']
            port_num = port_elem['text'].strip()
            
            # Find nearest signal name within 300px
            signal_name = None
            min_dist = float('inf')
            
            for sig in input_signals:
                dist = ((sig['x'] - port_x)**2 + (sig['y'] - port_y)**2)**0.5
                if dist < min_dist and dist < 300:
                    min_dist = dist
                    signal_name = sig['name']
            
            if signal_name:
                # Port has a named signal - group by signal name
                if signal_name not in signal_to_ports:
                    signal_to_ports[signal_name] = []
                signal_to_ports[signal_name].append({'x': port_x, 'y': port_y, 'port_num': port_num})
                matched_signals.add(signal_name)
            else:
                # Port without signal name - keep as separate node
                unnamed_port_nodes.append({
                    'x': port_x,
                    'y': port_y,
                    'port_num': port_num
                })
        
        # Create INPUT nodes for named signals (average position if multiple ports)
        for signal_name, port_positions in signal_to_ports.items():
            avg_x = sum(p['x'] for p in port_positions) / len(port_positions)
            avg_y = sum(p['y'] for p in port_positions) / len(port_positions)
            
            port_id = f"INPUT_{signal_name}"
            nodes[port_id] = {
                'id': port_id,
                'type': 'input',
                'label': signal_name,
                'signal_name': signal_name,
                'port_numbers': [p['port_num'] for p in port_positions],
                'x': avg_x,
                'y': avg_y,
                'original_type': 'text'
            }
            port_to_signal[port_id] = signal_name
        
        # Create INPUT nodes for orphaned signals (no port within 300px)
        # These need special handling - match directly to nearby polylines
        orphaned_signal_nodes = []
        for sig in input_signals:
            if sig['name'] not in matched_signals:
                port_id = f"INPUT_{sig['name']}"
                nodes[port_id] = {
                    'id': port_id,
                    'type': 'input',
                    'label': sig['name'],
                    'signal_name': sig['name'],
                    'port_numbers': [],  # No associated port
                    'x': sig['x'],
                    'y': sig['y'],
                    'original_type': 'text'
                }
                port_to_signal[port_id] = sig['name']
                orphaned_signal_nodes.append(port_id)
        
        print(f"   ℹ️  Found {len(orphaned_signal_nodes)} orphaned signals (will use 2000px radius)")
        
        # Create separate INPUT nodes for each unnamed port
        for idx, port_info in enumerate(unnamed_port_nodes):
            port_id = f"INPUT_UnnamedInput_{port_info['port_num']}"
            nodes[port_id] = {
                'id': port_id,
                'type': 'input',
                'label': f"UnnamedInput_{port_info['port_num']}",
                'signal_name': f"UnnamedInput_{port_info['port_num']}",
                'port_numbers': [port_info['port_num']],
                'x': port_info['x'],
                'y': port_info['y'],
                'original_type': 'text'
            }
        
        # Fourth pass: Create unique OUTPUT SIGNAL nodes (deduplicate by name)
        output_by_name = {}
        for sig in output_signals:
            if sig['name'] not in output_by_name:
                output_by_name[sig['name']] = {'x': sig['x'], 'y': sig['y']}
            else:
                # Average positions if duplicate
                output_by_name[sig['name']]['x'] = (output_by_name[sig['name']]['x'] + sig['x']) / 2
                output_by_name[sig['name']]['y'] = (output_by_name[sig['name']]['y'] + sig['y']) / 2
        
        for sig_name, pos in output_by_name.items():
            sig_id = f"OUTPUT_{sig_name}"
            nodes[sig_id] = {
                'id': sig_id,
                'type': 'output',
                'label': sig_name,
                'signal_name': sig_name,
                'x': pos['x'],
                'y': pos['y'],
                'original_type': 'text'
            }
        
        # Fifth pass: Extract intermediate blocks (short alphabetic text)
        for elem in all_text_elements:
            text = elem['text']
            clean = text.strip()
            
            # Skip if already classified
            if clean.startswith('<') or clean.startswith('/'):
                continue
            if any(clean == port['text'] for port in input_ports):
                continue
            if any(clean == sig['name'] for sig in output_signals):
                continue
            if text.strip('<>') in [sig['name'] for sig in input_signals]:
                continue
            
            # Intermediate blocks: short alphabetic text like "DC", "AND", "OR"
            if (2 <= len(clean) <= 10 and 
                clean.replace(' ', '').replace('_', '').isalpha()):
                block_id = f"BLOCK_{len(nodes)}"
                nodes[block_id] = {
                    'id': block_id,
                    'type': 'intermediate',
                    'label': clean,
                    'x': elem['x'],
                    'y': elem['y'],
                    'original_type': 'text'
                }
        
        return nodes, orphaned_signal_nodes
    
    def _extract_shape_blocks(self, soup: BeautifulSoup) -> Dict[str, Dict]:
        """
        Extract blocks represented by shapes (rect/path) that might not have text labels.
        These are typically intermediate logic blocks (AND, OR, switches, etc.)
        
        Args:
            soup: BeautifulSoup parsed SVG
            
        Returns:
            Dictionary of shape-based nodes
        """
        nodes = {}
        shape_id = 0
        
        # Find all <g> elements that contain shapes but might not have text
        for g_elem in soup.find_all('g'):
            # Skip if this group already has text (already processed)
            if g_elem.find('text'):
                continue
            
            # Look for rect or path shapes that define a block
            rect = g_elem.find('rect')
            if rect:
                # Get rectangle bounds
                x = float(rect.get('x', 0))
                y = float(rect.get('y', 0))
                width = float(rect.get('width', 0))
                height = float(rect.get('height', 0))
                
                # Skip very large or very small shapes
                if width < 5 or height < 5 or width > 200 or height > 200:
                    continue
                
                # Center of the rectangle
                center_x = x + width / 2
                center_y = y + height / 2
                
                # Get accumulated transform
                transform_matrix = self._get_absolute_transform(rect)
                x_abs, y_abs = self._apply_transform_to_point(center_x, center_y, transform_matrix)
                
                # Create intermediate node
                node_id = f"shape_block_{shape_id}"
                shape_id += 1
                
                nodes[node_id] = {
                    'id': node_id,
                    'label': f'Block_{shape_id}',
                    'type': 'intermediate',
                    'x': x_abs,
                    'y': y_abs,
                    'original_type': 'shape'
                }
        
        return nodes
    
    def _point_to_segment_distance(self, px: float, py: float, 
                                   x1: float, y1: float, x2: float, y2: float) -> float:
        """
        Calculate perpendicular distance from point (px, py) to line segment (x1,y1)-(x2,y2).
        
        Args:
            px, py: Point coordinates
            x1, y1: Segment start coordinates
            x2, y2: Segment end coordinates
            
        Returns:
            Minimum distance from point to segment
        """
        import math
        
        # Vector from segment start to point
        dx = x2 - x1
        dy = y2 - y1
        
        # Handle zero-length segment
        segment_length_sq = dx*dx + dy*dy
        if segment_length_sq == 0:
            return math.sqrt((px - x1)**2 + (py - y1)**2)
        
        # Calculate projection parameter t (where point projects onto line)
        # t = 0: projects to (x1,y1), t = 1: projects to (x2,y2)
        t = max(0, min(1, ((px - x1) * dx + (py - y1) * dy) / segment_length_sq))
        
        # Find projection point on segment
        proj_x = x1 + t * dx
        proj_y = y1 + t * dy
        
        # Return distance from point to projection
        return math.sqrt((px - proj_x)**2 + (py - proj_y)**2)
    
    def _extract_polylines_with_transforms(self, soup: BeautifulSoup) -> List[Dict]:
        """
        Extract all polyline elements with absolute coordinates for all segments.
        
        Args:
            soup: BeautifulSoup parsed SVG
            
        Returns:
            List of polyline dictionaries with all segment points
        """
        polylines = []
        
        for polyline_elem in soup.find_all('polyline'):
            points_str = polyline_elem.get('points', '')
            if not points_str:
                continue
            
            # Parse points: "x1,y1 x2,y2 x3,y3 ..."
            point_pairs = points_str.strip().split()
            if len(point_pairs) < 2:
                continue
            
            try:
                # Get accumulated transform matrix
                transform_matrix = self._get_absolute_transform(polyline_elem)
                
                # Transform all points
                transformed_points = []
                for point_str in point_pairs:
                    coords = point_str.split(',')
                    x, y = float(coords[0]), float(coords[1])
                    x_abs, y_abs = self._apply_transform_to_point(x, y, transform_matrix)
                    transformed_points.append((x_abs, y_abs))
                
                # Store polyline with all segments
                polylines.append({
                    'points': transformed_points,
                    'start_x': transformed_points[0][0],
                    'start_y': transformed_points[0][1],
                    'end_x': transformed_points[-1][0],
                    'end_y': transformed_points[-1][1]
                })
                
            except (ValueError, IndexError) as e:
                continue
        
        return polylines
    
    def _match_polylines_to_nodes(self, polylines: List[Dict], nodes: Dict[str, Dict], 
                                  orphaned_signals: List[str] = None,
                                  max_distance: float = 1500.0) -> List[Dict]:
        """
        Match polylines to nodes using segment-based proximity.
        Checks if any polyline segment passes near a node (100px threshold for segments).
        Also matches endpoints (1500px threshold for normal, 2000px for orphaned signals).
        
        Args:
            polylines: List of polyline dictionaries with all segment points
            nodes: Dictionary of nodes
            orphaned_signals: List of orphaned signal node IDs (use larger radius)
            max_distance: Maximum distance for endpoint matching (pixels)
            
        Returns:
            List of connection dictionaries
        """
        connections = []
        orphaned_signals = orphaned_signals or []
        segment_threshold = 100.0  # Stricter threshold for segment proximity
        
        print(f"\n   🔗 Matching polylines to nodes (segment: {segment_threshold}px, endpoint: {max_distance}px)...")
        
        matched_count = 0
        for polyline in polylines:
            points = polyline['points']
            start_x, start_y = polyline['start_x'], polyline['start_y']
            end_x, end_y = polyline['end_x'], polyline['end_y']
            
            # Track nodes found along this polyline's path
            nodes_on_path = []
            
            # Check each segment of the polyline against all nodes
            for i in range(len(points) - 1):
                x1, y1 = points[i]
                x2, y2 = points[i + 1]
                
                # Find nodes near this segment
                for node_id, node in nodes.items():
                    if node_id in [n[0] for n in nodes_on_path]:  # Skip if already added
                        continue
                    
                    dist = self._point_to_segment_distance(node['x'], node['y'], x1, y1, x2, y2)
                    
                    if dist < segment_threshold:
                        # Calculate segment position (0=start, 1=end) for ordering
                        seg_mid_x = (x1 + x2) / 2
                        nodes_on_path.append((node_id, seg_mid_x))
            
            # Also check endpoints with larger radius for orphaned signals
            from_node = self._find_nearest_node(start_x, start_y, nodes, max_distance, orphaned_signals)
            to_node = self._find_nearest_node(end_x, end_y, nodes, max_distance, orphaned_signals)
            
            # Add endpoint nodes if not already in path
            if from_node and from_node not in [n[0] for n in nodes_on_path]:
                nodes_on_path.insert(0, (from_node, start_x))
            if to_node and to_node not in [n[0] for n in nodes_on_path]:
                nodes_on_path.append((to_node, end_x))
            
            # Sort nodes by X position (left to right flow)
            nodes_on_path.sort(key=lambda x: x[1])
            
            # Create connections between consecutive nodes along the path
            for i in range(len(nodes_on_path) - 1):
                from_id = nodes_on_path[i][0]
                to_id = nodes_on_path[i + 1][0]
                
                if from_id != to_id:
                    from_x = nodes[from_id]['x']
                    to_x = nodes[to_id]['x']
                    
                    # Ensure left-to-right flow
                    if from_x < to_x:
                        connections.append({
                            'from': from_id,
                            'to': to_id,
                            'type': 'polyline',
                            'distance': abs(to_x - from_x)
                        })
                        matched_count += 1
        
        print(f"      Matched {matched_count} connections from {len(polylines)} polylines")
        
        # Remove duplicate connections and keep shortest distance
        unique_connections = {}
        for conn in connections:
            key = (conn['from'], conn['to'])
            if key not in unique_connections or conn['distance'] < unique_connections[key]['distance']:
                unique_connections[key] = conn
        
        result = list(unique_connections.values())
        if len(result) < len(connections):
            print(f"      Removed {len(connections) - len(result)} duplicate connections")
        
        return result
    
    def _redirect_isolated_signals(self, nodes: Dict[str, Dict], connections: List[Dict]) -> List[Dict]:
        """
        Redirect isolated INPUT signal nodes to their connected UnnamedInput port replicas.
        
        When multiple ports share the same number at different locations, a named signal
        might match to a disconnected port while an unnamed port at a different location
        has the actual polyline connections. This function redirects such cases.
        
        Args:
            nodes: Dictionary of all nodes
            connections: List of connections
            
        Returns:
            Updated connections list with redirections added
        """
        # Find which nodes have connections
        connected_nodes = set()
        for conn in connections:
            connected_nodes.add(conn['from'])
            connected_nodes.add(conn['to'])
        
        # Find isolated INPUT nodes with signal names
        isolated_signals = []
        for node_id, node in nodes.items():
            if node_id.startswith('INPUT_') and not node_id.startswith('INPUT_UnnamedInput_'):
                if node_id not in connected_nodes:
                    isolated_signals.append(node_id)
        
        if not isolated_signals:
            return connections
        
        print(f"   🔄 Found {len(isolated_signals)} isolated signal nodes, checking for port replicas...")
        
        # For each isolated signal, find UnnamedInput nodes with same port numbers
        new_connections = []
        for signal_id in isolated_signals:
            signal_node = nodes[signal_id]
            signal_ports = set(signal_node.get('port_numbers', []))
            signal_name = signal_node.get('signal_name', '')
            
            if not signal_ports:
                continue
            
            # Find UnnamedInput nodes with matching port numbers that ARE connected
            for node_id, node in nodes.items():
                if not node_id.startswith('INPUT_UnnamedInput_'):
                    continue
                
                unnamed_ports = set(node.get('port_numbers', []))
                
                # Check if they share any port numbers
                if signal_ports & unnamed_ports and node_id in connected_nodes:
                    # Create alias/redirection: signal -> unnamed port
                    new_connections.append({
                        'from': signal_id,
                        'to': node_id,
                        'type': 'port_replica',
                        'distance': 0.0
                    })
                    print(f"      ✅ Redirected {signal_name} → {node_id} (shared port {list(signal_ports & unnamed_ports)[0]})")
                    break
        
        return connections + new_connections
    
    def _add_horizontal_lane_connections(self, nodes: Dict[str, Dict], connections: List[Dict]) -> List[Dict]:
        """
        Add connections from INPUT signals to blocks/outputs in the same horizontal lane.
        
        In logic diagrams, signals flow left-to-right. Input labels on the left edge
        connect to blocks/outputs at similar Y-coordinates (same "signal lane").
        
        Args:
            nodes: Dictionary of all nodes
            connections: Existing connections
            
        Returns:
            Updated connections with lane-based connections added
        """
        new_connections = []
        
        # Find INPUT nodes on left edge (x < 100)
        input_nodes = [(nid, node) for nid, node in nodes.items() 
                       if nid.startswith('INPUT_') and node['x'] < 100]
        
        # Find potential target nodes (blocks and outputs to the right)
        target_nodes = [(nid, node) for nid, node in nodes.items()
                        if (nid.startswith('BLOCK_') or nid.startswith('OUTPUT_')) and node['x'] > 100]
        
        print(f"   🔀 Connecting {len(input_nodes)} inputs to targets in same horizontal lane...")
        
        for input_id, input_node in input_nodes:
            input_y = input_node['y']
            input_label = input_node.get('label', '')
            
            # Find nearest target in same lane (Y within 50px, closest X)
            best_target = None
            min_distance = float('inf')
            
            for target_id, target_node in target_nodes:
                y_diff = abs(target_node['y'] - input_y)
                if y_diff < 50:  # Same horizontal lane
                    x_diff = target_node['x'] - input_node['x']
                    if x_diff > 0:  # Target is to the right (correct flow direction)
                        distance = (x_diff**2 + y_diff**2)**0.5
                        if distance < min_distance:
                            min_distance = distance
                            best_target = (target_id, target_node)
            
            if best_target:
                target_id, target_node = best_target
                target_label = target_node.get('label', target_id)
                new_connections.append({
                    'from': input_id,
                    'to': target_id,
                    'type': 'lane',
                    'distance': min_distance
                })
                print(f"      ✅ {input_label[:25]:25s} → {target_label[:20]:20s} (lane, {min_distance:.0f}px)")
        
        return connections + new_connections
    
    def _find_nearest_node(self, x: float, y: float, nodes: Dict[str, Dict], 
                          max_distance: float, orphaned_signals: List[str] = None) -> str:
        """
        Find the nearest node to a given point.
        Uses 2000px radius for orphaned signals to allow distant connections.
        
        Args:
            x, y: Coordinates to search from
            nodes: Dictionary of nodes
            max_distance: Maximum distance to consider for normal nodes
            orphaned_signals: List of orphaned signal node IDs (use 2000px radius)
            
        Returns:
            Node ID of nearest node, or None
        """
        nearest_node = None
        min_distance = max_distance
        orphaned_signals = orphaned_signals or []
        
        for node_id, node_info in nodes.items():
            node_x = node_info['x']
            node_y = node_info['y']
            
            # Euclidean distance
            distance = math.sqrt((x - node_x) ** 2 + (y - node_y) ** 2)
            
            # Use 2000px radius for orphaned signals, normal max_distance for others
            effective_max_distance = 2000.0 if node_id in orphaned_signals else max_distance
            
            if distance < min_distance and distance < effective_max_distance:
                min_distance = distance
                nearest_node = node_id
        
        return nearest_node
    
    def _classify_node_type(self, block_type: str, name: str) -> str:
        """
        Classify node as input, output, or intermediate.
        
        Args:
            block_type: Block type hint
            name: Node label/name
            
        Returns:
            Node type: 'input', 'output', or 'intermediate'
        """
        block_type_lower = block_type.lower()
        name_lower = name.lower()
        name_clean = name.strip('<>() ')
        
        # Exclude pure numeric nodes
        if name_clean.replace('.', '').replace('-', '').replace('+', '').isdigit():
            return 'intermediate'
        
        # Must contain at least one letter
        if not any(c.isalpha() for c in name_clean):
            return 'intermediate'
        
        # Check block type
        if any(t in block_type_lower for t in ['inport', 'input']):
            return 'input'
        if any(t in block_type_lower for t in ['outport', 'output']):
            return 'output'
        
        # Heuristic: underscore or camelCase indicates signal
        has_underscore = '_' in name_clean
        has_mixed_case = any(c.isupper() for c in name_clean) and any(c.islower() for c in name_clean)
        
        if has_underscore or has_mixed_case:
            # Check if it's an OUTPUT
            if any(keyword in name_lower for keyword in ['cmmrtm', 'cmmusrif', 'rtm_', 'usrif_']):
                return 'output'
            
            # Check if it's an INPUT
            if any(keyword in name_lower for keyword in ['cmmmod', 'cmmsig', 'mod_', 'sig_']):
                return 'input'
            
            # Default for signals: input
            return 'input'
        
        # Check for output patterns
        if any(keyword in name_lower for keyword in ['output', 'out_', 'result', 'rtm', 'req']):
            return 'output'
        
        # Check for input patterns
        if any(keyword in name_lower for keyword in ['input', 'in_', 'param', 'sig']):
            return 'input'
        
        # Default: intermediate
        return 'intermediate'
    
    def _chain_through_intermediates(self, connections: List[Dict], nodes: Dict[str, Dict]) -> List[Dict]:
        """
        Chain connections from INPUT signals to OUTPUT signals through intermediates.
        
        New simplified logic:
        - Inputs are already classified (angle bracket signals)
        - Outputs are already classified (long signal names)
        - Just trace from each input through any path to reach outputs
        
        Args:
            connections: List of direct connections
            nodes: Dictionary of nodes
            
        Returns:
            List of input→output signal mappings
        """
        # Build adjacency graph
        graph = {}
        for conn in connections:
            from_id = conn['from']
            to_id = conn['to']
            
            if from_id not in graph:
                graph[from_id] = []
            graph[from_id].append(to_id)
        
        # Get all input and output nodes
        inputs = [nid for nid, n in nodes.items() if n['type'] == 'input']
        outputs = [nid for nid, n in nodes.items() if n['type'] == 'output']
        
        print(f"\n   🔗 Tracing from {len(inputs)} inputs to {len(outputs)} outputs...")
        
        # BFS from each input to find all reachable outputs
        chained = []
        for input_id in inputs:
            visited = set()
            queue = [input_id]
            
            while queue:
                current = queue.pop(0)
                
                if current in visited:
                    continue
                visited.add(current)
                
                # If reached an output, record the mapping
                if current != input_id and nodes[current]['type'] == 'output':
                    chained.append({
                        'from': input_id,
                        'to': current,
                        'from_label': nodes[input_id]['label'],
                        'to_label': nodes[current]['label']
                    })
                
                # Continue searching through neighbors
                if current in graph:
                    for neighbor in graph[current]:
                        if neighbor not in visited:
                            queue.append(neighbor)
        
        print(f"   ✅ Created {len(chained)} input→output signal mappings")
        
        return chained
    
    def _debug_coordinate_ranges(self, nodes: Dict[str, Dict], polylines: List[Dict]):
        """
        Debug helper: Print coordinate ranges to verify alignment.
        
        Args:
            nodes: Dictionary of nodes
            polylines: List of polylines
        """
        if not nodes or not polylines:
            return
        
        # Node coordinate ranges
        node_xs = [n['x'] for n in nodes.values()]
        node_ys = [n['y'] for n in nodes.values()]
        
        # Polyline coordinate ranges
        poly_xs = []
        poly_ys = []
        for p in polylines:
            poly_xs.extend([p['start_x'], p['end_x']])
            poly_ys.extend([p['start_y'], p['end_y']])
        
        print(f"\n   📐 Coordinate Ranges:")
        print(f"      Nodes: X=[{min(node_xs):.1f}, {max(node_xs):.1f}], Y=[{min(node_ys):.1f}, {max(node_ys):.1f}]")
        print(f"      Polylines: X=[{min(poly_xs):.1f}, {max(poly_xs):.1f}], Y=[{min(poly_ys):.1f}, {max(poly_ys):.1f}]")
        
        # Check if ranges overlap
        x_overlap = not (max(node_xs) < min(poly_xs) or min(node_xs) > max(poly_xs))
        y_overlap = not (max(node_ys) < min(poly_ys) or min(node_ys) > max(poly_ys))
        
        if x_overlap and y_overlap:
            print(f"      ✅ Coordinate spaces overlap - matching should work!")
        else:
            print(f"      ⚠️  Coordinate spaces don't overlap - check transforms!")
