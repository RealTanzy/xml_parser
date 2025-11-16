"""
Improved Line Follower V2 - Treats intermediate nodes as transparent pass-throughs.
Creates direct connections from inputs to outputs by collapsing intermediate hops.
"""

from typing import Dict, List, Set, Tuple
from collections import deque


class ImprovedLineFollower:
    """
    Enhanced line follower that collapses intermediate nodes into direct input→output paths.
    Uses graph transitive closure to create direct connections.
    """
    
    def __init__(self, nodes: Dict, connections: List[Dict]):
        """
        Initialize the line follower with nodes and connections.
        
        Args:
            nodes: Dictionary of all nodes {id: {type, label, x, y, ...}}
            connections: List of connection dictionaries {from, to, ...}
        """
        self.nodes = nodes
        self.connections = self._validate_connections(connections)
        
        # Separate nodes by type
        self.input_nodes = self._get_nodes_by_type('input')
        self.output_nodes = self._get_nodes_by_type('output')
        self.intermediate_nodes = self._get_nodes_by_type('intermediate')
        
        # Build adjacency lists
        self.forward_graph = self._build_adjacency_list()
        
        print(f"\n🔧 IMPROVED LINE FOLLOWER V2 - Transparent Intermediates")
        print(f"   Inputs: {len(self.input_nodes)}, Outputs: {len(self.output_nodes)}, Intermediates: {len(self.intermediate_nodes)}")
        print(f"   Raw connections: {len(self.connections)}")
        
        # Compute direct paths (collapse intermediates)
        self.direct_paths = self._compute_direct_paths()
        print(f"   ✅ Computed {len(self.direct_paths)} direct input→output paths (intermediates collapsed)")
    
    def _validate_connections(self, connections: List[Dict]) -> List[Dict]:
        """Remove invalid connections."""
        valid = []
        for conn in connections:
            if conn['from'] in self.nodes and conn['to'] in self.nodes:
                valid.append(conn)
        return valid
    
    def _get_nodes_by_type(self, node_type: str) -> List[str]:
        """Get all node IDs of a specific type."""
        return [nid for nid, info in self.nodes.items() if info['type'] == node_type]
    
    def _build_adjacency_list(self) -> Dict[str, Set[str]]:
        """Build forward adjacency list using sets for deduplication."""
        graph = {node_id: set() for node_id in self.nodes.keys()}
        
        for conn in self.connections:
            from_node = conn['from']
            to_node = conn['to']
            graph[from_node].add(to_node)
        
        return graph
    
    def _compute_direct_paths(self) -> List[Tuple[str, str, List[str]]]:
        """
        Compute direct input→output paths by treating intermediates as transparent.
        Uses BFS to find all paths from each input to all reachable outputs.
        
        Returns:
            List of (input_id, output_id, intermediate_ids) tuples
        """
        direct_paths = []
        
        for input_id in self.input_nodes:
            # BFS from this input to find all reachable outputs
            visited = set()
            queue = deque([(input_id, [])])  # (current_node, path_of_intermediates)
            
            while queue:
                current, intermediate_path = queue.popleft()
                
                if current in visited:
                    continue
                visited.add(current)
                
                # Check if we reached an output
                if current in self.output_nodes and current != input_id:
                    direct_paths.append((input_id, current, intermediate_path))
                    continue  # Don't traverse beyond outputs
                
                # Traverse to neighbors
                for next_node in self.forward_graph.get(current, []):
                    if next_node not in visited:
                        # Track intermediate nodes passed through
                        new_path = intermediate_path.copy()
                        if next_node in self.intermediate_nodes:
                            new_path.append(next_node)
                        
                        queue.append((next_node, new_path))
        
        return direct_paths
    
    def get_direct_mappings(self) -> List[Tuple[str, str]]:
        """
        Get direct input→output mappings (output_name, input_name).
        
        Returns:
            List of (output_name, input_name) tuples
        """
        mappings = []
        
        for input_id, output_id, intermediates in self.direct_paths:
            input_name = self.nodes[input_id]['label']
            output_name = self.nodes[output_id]['label']
            mappings.append((output_name, input_name))
        
        return mappings
    
    def trace_all_paths(self) -> List[Tuple[str, str]]:
        """
        Main method to trace all paths from inputs to outputs.
        Treats intermediate nodes as transparent pass-throughs.
        
        Returns:
            List of (output_name, input_name) tuples
        """
        print(f"\n🎯 TRACING DIRECT PATHS (intermediates transparent)...")
        
        mappings = []
        connected_inputs = set()
        
        # Group paths by input for display
        paths_by_input = {}
        for input_id, output_id, intermediates in self.direct_paths:
            if input_id not in paths_by_input:
                paths_by_input[input_id] = []
            paths_by_input[input_id].append((output_id, intermediates))
        
        # Display results
        for idx, input_id in enumerate(self.input_nodes, 1):
            input_name = self.nodes[input_id]['label']
            
            if input_id in paths_by_input:
                outputs = paths_by_input[input_id]
                connected_inputs.add(input_id)
                
                print(f"   ✅ [{idx}/{len(self.input_nodes)}] '{input_name}' → {len(outputs)} output(s)")
                
                for output_id, intermediates in outputs:
                    output_name = self.nodes[output_id]['label']
                    mappings.append((output_name, input_name))
                    
                    # Show intermediate nodes if present
                    if intermediates and len(intermediates) <= 3:
                        inter_labels = [self.nodes[iid]['label'] for iid in intermediates]
                        print(f"      via [{', '.join(inter_labels)}] → {output_name}")
                    elif intermediates:
                        print(f"      via {len(intermediates)} intermediates → {output_name}")
                    else:
                        print(f"      direct → {output_name}")
            else:
                print(f"   ⚠️  [{idx}/{len(self.input_nodes)}] '{input_name}' - isolated")
        
        # Summary
        print(f"\n✅ TOTAL DIRECT PATHS: {len(mappings)}")
        print(f"   • {len(connected_inputs)}/{len(self.input_nodes)} inputs connected ({len(connected_inputs)*100//len(self.input_nodes) if self.input_nodes else 0}%)")
        print(f"   • {len(set(m[0] for m in mappings))}/{len(self.output_nodes)} outputs reachable")
        
        isolated_count = len(self.input_nodes) - len(connected_inputs)
        if isolated_count > 0:
            print(f"   ⚠️  {isolated_count} inputs isolated")
        
        return mappings
    
    def trace_detailed_paths_with_intermediates(self) -> List[Dict]:
        """
        Get detailed path information including intermediate nodes.
        
        Returns:
            List of path dictionaries with full details
        """
        detailed_paths = []
        
        print(f"\n🗺️ DETAILED PATH ANALYSIS...")
        
        # Group by input
        paths_by_input = {}
        for input_id, output_id, intermediates in self.direct_paths:
            if input_id not in paths_by_input:
                paths_by_input[input_id] = []
            paths_by_input[input_id].append((output_id, intermediates))
        
        for input_id in sorted(paths_by_input.keys(), key=lambda x: self.nodes[x]['label']):
            input_name = self.nodes[input_id]['label']
            print(f"\n🟢 INPUT: '{input_name}'")
            
            for output_id, intermediate_ids in paths_by_input[input_id]:
                output_name = self.nodes[output_id]['label']
                
                # Build full path
                full_path = [input_name]
                intermediate_labels = []
                
                for inter_id in intermediate_ids:
                    inter_label = self.nodes[inter_id]['label']
                    full_path.append(inter_label)
                    intermediate_labels.append({'label': inter_label, 'type': 'intermediate'})
                
                full_path.append(output_name)
                
                # Visualization
                path_viz = f"   🟢 {input_name}"
                for inter in intermediate_labels:
                    path_viz += f" → 🟦[{inter['label']}]"
                path_viz += f" → 🔴 {output_name}"
                
                print(path_viz)
                
                detailed_paths.append({
                    'input': input_name,
                    'output': output_name,
                    'path': full_path,
                    'intermediates': intermediate_labels,
                    'path_length': len(full_path) - 1,
                    'visualization': path_viz
                })
        
        print(f"\n✅ Found {len(detailed_paths)} complete direct paths")
        return detailed_paths
    
    def get_connectivity_summary(self) -> Dict:
        """Get summary statistics."""
        mappings = self.get_direct_mappings()
        
        # Count unique inputs and outputs
        unique_inputs = len(set(m[1] for m in mappings))
        unique_outputs = len(set(m[0] for m in mappings))
        
        # Calculate average path length
        avg_path_length = 0
        if self.direct_paths:
            total_length = sum(len(intermediates) + 1 for _, _, intermediates in self.direct_paths)
            avg_path_length = total_length / len(self.direct_paths)
        
        return {
            'total_mappings': len(mappings),
            'total_inputs': len(self.input_nodes),
            'total_outputs': len(self.output_nodes),
            'inputs_with_outputs': unique_inputs,
            'outputs_with_inputs': unique_outputs,
            'avg_path_length': avg_path_length,
            'connectivity_rate': (unique_inputs * 100 // len(self.input_nodes)) if self.input_nodes else 0
        }
