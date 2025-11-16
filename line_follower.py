"""
Line Follower Path Tracer
Traces actual paths from inputs to outputs by following connections,
treating all intermediate blocks as transparent pass-throughs.
"""

from typing import Dict, List, Tuple, Set
from collections import deque


class LineFollowerAnalyzer:
    """Analyzes graph by following actual connection paths from inputs to outputs."""
    
    def __init__(self, nodes: Dict[str, Dict], connections: List[Dict]):
        """
        Initialize the line follower analyzer with robust validation.
        
        Args:
            nodes: Dictionary mapping node IDs to node information
            connections: List of connection dictionaries with 'from' and 'to' keys
        """
        self.nodes = nodes if nodes else {}
        self.connections = connections if connections else []
        
        # Validate connections reference valid nodes
        self.connections = self._validate_connections()
        
        # Build optimized adjacency lists with deduplication
        self.forward_graph = self._build_adjacency_list()
        self.reverse_graph = self._build_reverse_adjacency_list()
        
        # Identify input and output nodes
        self.input_nodes = self._get_nodes_by_type('input')
        self.output_nodes = self._get_nodes_by_type('output')
        self.intermediate_nodes = self._get_nodes_by_type('intermediate')
        
        # Create output set for fast lookup
        self.output_set = set(self.output_nodes)
        
        # Cache for reachability results
        self._reachability_cache = {}
    
    def _validate_connections(self) -> List[Dict]:
        """Validate connections reference existing nodes."""
        valid_connections = []
        invalid_count = 0
        
        for conn in self.connections:
            if 'from' in conn and 'to' in conn:
                if conn['from'] in self.nodes and conn['to'] in self.nodes:
                    valid_connections.append(conn)
                else:
                    invalid_count += 1
        
        if invalid_count > 0:
            print(f"   ⚠️  Filtered {invalid_count} invalid connections (referencing non-existent nodes)")
        
        return valid_connections
    
    def _build_adjacency_list(self) -> Dict[str, List[str]]:
        """Build optimized forward adjacency list with deduplication."""
        graph = {node_id: [] for node_id in self.nodes.keys()}
        
        # Use sets to avoid duplicates, then convert to lists
        edge_sets = {node_id: set() for node_id in self.nodes.keys()}
        
        for connection in self.connections:
            from_node = connection['from']
            to_node = connection['to']
            if from_node in edge_sets:
                edge_sets[from_node].add(to_node)
            else:
                edge_sets[from_node] = {to_node}
        
        # Convert sets to lists
        for node_id, edges in edge_sets.items():
            graph[node_id] = list(edges)
        
        return graph
    
    def _build_reverse_adjacency_list(self) -> Dict[str, List[str]]:
        """Build optimized reverse adjacency list with deduplication."""
        graph = {node_id: [] for node_id in self.nodes.keys()}
        
        # Use sets to avoid duplicates
        edge_sets = {node_id: set() for node_id in self.nodes.keys()}
        
        for connection in self.connections:
            from_node = connection['from']
            to_node = connection['to']
            if to_node in edge_sets:
                edge_sets[to_node].add(from_node)
            else:
                edge_sets[to_node] = {from_node}
        
        # Convert sets to lists
        for node_id, edges in edge_sets.items():
            graph[node_id] = list(edges)
        
        return graph
    
    def _get_nodes_by_type(self, node_type: str) -> List[str]:
        """Get all nodes of a specific type."""
        return [
            node_id 
            for node_id, node_info in self.nodes.items() 
            if node_info['type'] == node_type
        ]
    
    def trace_all_paths(self) -> List[Tuple[str, str]]:
        """
        Optimized path tracing from inputs to outputs using DFS.
        Uses cached DFS with early termination and progress tracking.
        
        Returns:
            List of (output_name, input_name) tuples
        """
        mappings = []
        
        print(f"\n🎯 LINE FOLLOWER - DFS tracing from {len(self.input_nodes)} inputs to {len(self.output_nodes)} outputs...")
        print(f"   Total nodes: {len(self.nodes)}, Intermediate: {len(self.intermediate_nodes)}, Connections: {len(self.connections)}")
        
        # Early exit if no inputs or outputs
        if not self.input_nodes or not self.output_nodes:
            print("   ⚠️  No inputs or outputs found!")
            return mappings
        
        # Show node summary
        print(f"\n   📥 INPUT NODES ({len(self.input_nodes)}):")
        for input_id in self.input_nodes[:10]:  # Show first 10
            print(f"      • {self.nodes[input_id]['label']}")
        if len(self.input_nodes) > 10:
            print(f"      ... and {len(self.input_nodes) - 10} more")
        
        print(f"\n   📤 OUTPUT NODES ({len(self.output_nodes)}):")
        for output_id in self.output_nodes:
            print(f"      • {self.nodes[output_id]['label']}")
        
        print(f"\n   🔗 Following connections with optimized DFS...")
        
        # Batch process inputs with progress tracking and detailed paths
        connected_inputs = 0
        total_paths = 0
        all_paths = []  # Store path details
        
        for idx, input_id in enumerate(self.input_nodes, 1):
            input_name = self.nodes[input_id]['label']
            
            # Use cached reachability check
            reachable_outputs = self._follow_paths_forward_cached(input_id)
            
            if reachable_outputs:
                connected_inputs += 1
                path_count = len(reachable_outputs)
                total_paths += path_count
                
                # Get detailed paths for this input
                for output_id in reachable_outputs:
                    output_name = self.nodes[output_id]['label']
                    mappings.append((output_name, input_name))
                    
                    # Find path with intermediates
                    path = self._find_path_bfs(input_id, output_id)
                    if path and len(path) > 2:  # Has intermediates
                        intermediates = [self.nodes[nid]['label'] for nid in path[1:-1]]
                        all_paths.append({
                            'input': input_name,
                            'output': output_name,
                            'intermediates': intermediates
                        })
                
                # Display with intermediate info
                if path_count <= 3:  # Show details for simple cases
                    print(f"   ✅ [{idx}/{len(self.input_nodes)}] '{input_name}' → {path_count} output(s)")
                    for output_id in reachable_outputs:
                        output_name = self.nodes[output_id]['label']
                        path = self._find_path_bfs(input_id, output_id)
                        if path and len(path) > 2:
                            inter_labels = [self.nodes[nid]['label'] for nid in path[1:-1]]
                            print(f"      via [{', '.join(inter_labels)}] → {output_name}")
                        else:
                            print(f"      → {output_name}")
                else:  # Compact display
                    print(f"   ✅ [{idx}/{len(self.input_nodes)}] '{input_name}' → {path_count} outputs")
            else:
                # Only show first few isolated paths
                if idx <= 5 or len(self.input_nodes) < 20:
                    print(f"   ⚠️  [{idx}/{len(self.input_nodes)}] '{input_name}' - isolated")
        
        # Show summary
        print(f"\n✅ TOTAL PATHS: {len(mappings)}")
        print(f"   • {connected_inputs}/{len(self.input_nodes)} inputs connected")
        print(f"   • {len(set(m[0] for m in mappings))}/{len(self.output_nodes)} outputs reachable")
        if connected_inputs > 0:
            print(f"   • Avg paths per input: {len(mappings)/connected_inputs:.1f}")
        
        # Show paths with intermediates
        if all_paths:
            paths_with_inter = [p for p in all_paths if p['intermediates']]
            if paths_with_inter:
                print(f"   • {len(paths_with_inter)} paths pass through intermediate nodes")
        
        # Show isolated inputs
        isolated_count = len(self.input_nodes) - connected_inputs
        if isolated_count > 0:
            print(f"   ⚠️ {isolated_count} inputs isolated (no path to outputs)")
        
        return mappings
    
    def trace_detailed_paths_with_intermediates(self) -> List[Dict]:
        """
        Trace detailed paths showing complete route from each input to each output,
        including all intermediate nodes.
        
        Returns:
            List of dictionaries with path details
        """
        detailed_paths = []
        
        print(f"\n🗺️ DETAILED PATH TRACING...")
        
        for input_id in self.input_nodes:
            input_name = self.nodes[input_id]['label']
            
            # Find all reachable outputs
            reachable_outputs = self._follow_paths_forward_cached(input_id)
            
            if not reachable_outputs:
                continue
            
            print(f"\n🟢 INPUT: '{input_name}'")
            
            # For each reachable output, find the path
            for output_id in reachable_outputs:
                output_name = self.nodes[output_id]['label']
                
                # Find path with all intermediate nodes
                path = self._find_path_bfs(input_id, output_id)
                
                if path:
                    # Get labels for all nodes in path
                    path_labels = [self.nodes[node_id]['label'] for node_id in path]
                    path_types = [self.nodes[node_id]['type'] for node_id in path]
                    
                    # Extract intermediate nodes
                    intermediate_nodes = []
                    for i in range(1, len(path) - 1):
                        intermediate_nodes.append({
                            'label': path_labels[i],
                            'type': path_types[i]
                        })
                    
                    # Build path visualization
                    path_viz = f"   🟢 {input_name}"
                    for inter in intermediate_nodes:
                        if inter['type'] == 'intermediate':
                            path_viz += f" → 🟦[{inter['label']}]"
                        else:
                            path_viz += f" → {inter['label']}"
                    path_viz += f" → 🔴 {output_name}"
                    
                    print(path_viz)
                    
                    detailed_paths.append({
                        'input': input_name,
                        'output': output_name,
                        'path': path_labels,
                        'path_ids': path,
                        'intermediates': intermediate_nodes,
                        'path_length': len(path) - 1,
                        'visualization': path_viz
                    })
        
        print(f"\n✅ Found {len(detailed_paths)} complete paths with intermediate nodes")
        return detailed_paths
    
    def _follow_paths_forward(self, start_node: str, max_depth: int = 50) -> Set[str]:
        """
        Optimized DFS path following with early output detection.
        Uses iterative DFS with stack for better memory efficiency.
        
        Args:
            start_node: Starting node ID
            max_depth: Maximum path depth to prevent infinite loops
            
        Returns:
            Set of output node IDs that can be reached
        """
        reachable_outputs = set()
        visited = set()
        stack = [(start_node, 0)]  # (node_id, depth)
        
        while stack:
            current, depth = stack.pop()  # DFS: pop from end
            
            # Prevent infinite loops
            if depth > max_depth:
                continue
            
            if current in visited:
                continue
            
            visited.add(current)
            
            # Fast output check using set
            if current in self.output_set:
                reachable_outputs.add(current)
                # Continue to find all reachable outputs
            
            # Follow all connections from this node (DFS order)
            next_nodes = self.forward_graph.get(current, [])
            # Add in reverse order so we process them in original order
            for next_node in reversed(next_nodes):
                if next_node not in visited:
                    stack.append((next_node, depth + 1))
        
        return reachable_outputs
    
    def _follow_paths_forward_cached(self, start_node: str, max_depth: int = 50) -> Set[str]:
        """
        Optimized cached version of forward path following.
        Returns cached results if available.
        
        Args:
            start_node: Starting node ID
            max_depth: Maximum path depth
            
        Returns:
            Set of reachable output node IDs
        """
        # Check cache
        if start_node in self._reachability_cache:
            return self._reachability_cache[start_node]
        
        # Compute and cache
        result = self._follow_paths_forward(start_node, max_depth)
        self._reachability_cache[start_node] = result
        return result
    
    def trace_detailed_paths(self) -> List[Dict]:
        """
        Trace detailed paths showing the complete route from each input to each output.
        
        Returns:
            List of dictionaries with 'input', 'output', 'path', and 'path_length'
        """
        detailed_paths = []
        
        for input_id in self.input_nodes:
            input_name = self.nodes[input_id]['label']
            
            # Find all paths from this input to all outputs
            for output_id in self.output_nodes:
                output_name = self.nodes[output_id]['label']
                
                # Find shortest path
                path = self._find_path_bfs(input_id, output_id)
                
                if path:
                    # Get node labels for the path
                    path_labels = [self.nodes[node_id]['label'] for node_id in path]
                    
                    detailed_paths.append({
                        'input': input_name,
                        'output': output_name,
                        'path': path_labels,
                        'path_length': len(path) - 1,  # Number of connections
                        'intermediate_nodes': path_labels[1:-1]  # Exclude start and end
                    })
        
        return detailed_paths
    
    def _find_path_bfs(self, start: str, end: str, max_depth: int = 50) -> List[str]:
        """
        Find a path from start node to end node using DFS.
        Uses iterative DFS for better memory efficiency.
        
        Args:
            start: Start node ID
            end: End node ID
            max_depth: Maximum path length to prevent infinite loops
            
        Returns:
            List of node IDs representing the path, or empty list if no path exists
        """
        if start == end:
            return [start]
        
        if start not in self.nodes or end not in self.nodes:
            return []
        
        visited = set()
        stack = [(start, [start])]  # (current_node, path)
        
        while stack:
            current, path = stack.pop()  # DFS: pop from end
            
            # Prevent infinite loops
            if len(path) > max_depth:
                continue
            
            if current in visited:
                continue
            
            visited.add(current)
            
            # Check all next nodes
            next_nodes = self.forward_graph.get(current, [])
            for next_node in next_nodes:
                if next_node == end:
                    return path + [next_node]
                
                if next_node not in visited and next_node not in path:  # Prevent cycles
                    stack.append((next_node, path + [next_node]))
        
        return []
    
    def get_connectivity_summary(self) -> Dict:
        """
        Get a summary of the connectivity analysis.
        
        Returns:
            Dictionary with summary statistics
        """
        mappings = self.trace_all_paths()
        detailed_paths = self.trace_detailed_paths()
        
        # Count connections per output
        output_connections = {}
        for output, input_node in mappings:
            if output not in output_connections:
                output_connections[output] = []
            output_connections[output].append(input_node)
        
        # Count connections per input
        input_connections = {}
        for output, input_node in mappings:
            if input_node not in input_connections:
                input_connections[input_node] = []
            input_connections[input_node].append(output)
        
        return {
            'total_mappings': len(mappings),
            'total_inputs': len(self.input_nodes),
            'total_outputs': len(self.output_nodes),
            'total_intermediate_nodes': len(self.nodes) - len(self.input_nodes) - len(self.output_nodes),
            'total_connections': len(self.connections),
            'inputs_with_outputs': len(input_connections),
            'outputs_with_inputs': len(output_connections),
            'avg_path_length': sum(p['path_length'] for p in detailed_paths) / len(detailed_paths) if detailed_paths else 0,
            'output_connections': output_connections,
            'input_connections': input_connections
        }
