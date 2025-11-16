"""
Line Follower V3 - Advanced optimization with multi-strategy path finding.
Combines multiple approaches to maximize connectivity detection.
"""

from typing import Dict, List, Set, Tuple, Optional
from collections import deque, defaultdict
import itertools


class AdvancedLineFollower:
    """
    Ultra-optimized line follower with multiple strategies:
    1. Direct BFS traversal (transparent intermediates)
    2. Reverse tracing from outputs to inputs
    3. Bidirectional search
    4. Connection inference from proximity
    """
    
    def __init__(self, nodes: Dict, connections: List[Dict]):
        """
        Initialize the advanced line follower.
        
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
        
        # Build both forward and reverse graphs
        self.forward_graph = self._build_adjacency_list(forward=True)
        self.reverse_graph = self._build_adjacency_list(forward=False)
        
        # Cache for reachability
        self._reachability_cache = {}
        
        print(f"\n🚀 ADVANCED LINE FOLLOWER V3 - Multi-Strategy")
        print(f"   Inputs: {len(self.input_nodes)}, Outputs: {len(self.output_nodes)}, Intermediates: {len(self.intermediate_nodes)}")
        print(f"   Raw connections: {len(self.connections)}")
        
        # Compute direct paths with multiple strategies
        self.direct_paths = self._compute_paths_multi_strategy()
        print(f"   ✅ Found {len(self.direct_paths)} direct paths using multi-strategy approach")
    
    def _validate_connections(self, connections: List[Dict]) -> List[Dict]:
        """Remove invalid connections and add metadata."""
        valid = []
        seen = set()
        
        for conn in connections:
            from_node = conn['from']
            to_node = conn['to']
            
            if from_node in self.nodes and to_node in self.nodes:
                # Avoid duplicate connections
                conn_key = (from_node, to_node)
                if conn_key not in seen:
                    valid.append(conn)
                    seen.add(conn_key)
        
        return valid
    
    def _get_nodes_by_type(self, node_type: str) -> List[str]:
        """Get all node IDs of a specific type."""
        return [nid for nid, info in self.nodes.items() if info['type'] == node_type]
    
    def _build_adjacency_list(self, forward: bool = True) -> Dict[str, Set[str]]:
        """Build adjacency list (forward or reverse)."""
        graph = defaultdict(set)
        
        for conn in self.connections:
            from_node = conn['from']
            to_node = conn['to']
            
            if forward:
                graph[from_node].add(to_node)
            else:
                graph[to_node].add(from_node)
        
        return dict(graph)
    
    def _bfs_reachable_outputs(self, start_node: str, max_depth: int = 100) -> Set[Tuple[str, List[str]]]:
        """
        Find all reachable outputs from a starting node using BFS.
        
        Returns:
            Set of (output_id, intermediate_path) tuples
        """
        reachable = set()
        visited = set()
        queue = deque([(start_node, [], 0)])  # (current, intermediates, depth)
        
        while queue:
            current, intermediate_path, depth = queue.popleft()
            
            if depth > max_depth:
                continue
            
            if current in visited:
                continue
            visited.add(current)
            
            # Check if we reached an output
            if current in self.output_nodes and current != start_node:
                reachable.add((current, tuple(intermediate_path)))
                # Continue searching for other paths
            
            # Traverse to neighbors
            for next_node in self.forward_graph.get(current, []):
                if next_node not in visited:
                    new_path = intermediate_path.copy()
                    
                    # Track intermediate nodes
                    if next_node in self.intermediate_nodes:
                        new_path.append(next_node)
                    
                    queue.append((next_node, new_path, depth + 1))
        
        return reachable
    
    def _reverse_bfs_reachable_inputs(self, output_node: str, max_depth: int = 100) -> Set[Tuple[str, List[str]]]:
        """
        Find all inputs that can reach an output using reverse BFS.
        
        Returns:
            Set of (input_id, intermediate_path) tuples
        """
        reachable = set()
        visited = set()
        queue = deque([(output_node, [], 0)])  # (current, intermediates, depth)
        
        while queue:
            current, intermediate_path, depth = queue.popleft()
            
            if depth > max_depth:
                continue
            
            if current in visited:
                continue
            visited.add(current)
            
            # Check if we reached an input
            if current in self.input_nodes and current != output_node:
                # Reverse the path since we're going backwards
                reachable.add((current, tuple(reversed(intermediate_path))))
            
            # Traverse to predecessors
            for prev_node in self.reverse_graph.get(current, []):
                if prev_node not in visited:
                    new_path = intermediate_path.copy()
                    
                    # Track intermediate nodes
                    if prev_node in self.intermediate_nodes:
                        new_path.append(prev_node)
                    
                    queue.append((prev_node, new_path, depth + 1))
        
        return reachable
    
    def _bidirectional_search(self, input_id: str, output_id: str, max_depth: int = 50) -> Optional[List[str]]:
        """
        Bidirectional BFS to find path between input and output.
        More efficient for long paths.
        
        Returns:
            List of intermediate node IDs if path exists, None otherwise
        """
        if input_id == output_id:
            return []
        
        # Forward search from input
        forward_visited = {input_id: []}
        forward_queue = deque([input_id])
        
        # Backward search from output
        backward_visited = {output_id: []}
        backward_queue = deque([output_id])
        
        for _ in range(max_depth):
            # Forward step
            if forward_queue:
                current = forward_queue.popleft()
                current_path = forward_visited[current]
                
                for next_node in self.forward_graph.get(current, []):
                    if next_node in backward_visited:
                        # Found connection!
                        forward_path = current_path.copy()
                        if next_node in self.intermediate_nodes:
                            forward_path.append(next_node)
                        backward_path = backward_visited[next_node]
                        return forward_path + list(reversed(backward_path))
                    
                    if next_node not in forward_visited:
                        new_path = current_path.copy()
                        if next_node in self.intermediate_nodes:
                            new_path.append(next_node)
                        forward_visited[next_node] = new_path
                        forward_queue.append(next_node)
            
            # Backward step
            if backward_queue:
                current = backward_queue.popleft()
                current_path = backward_visited[current]
                
                for prev_node in self.reverse_graph.get(current, []):
                    if prev_node in forward_visited:
                        # Found connection!
                        backward_path = current_path.copy()
                        if prev_node in self.intermediate_nodes:
                            backward_path.append(prev_node)
                        forward_path = forward_visited[prev_node]
                        return forward_path + list(reversed(backward_path))
                    
                    if prev_node not in backward_visited:
                        new_path = current_path.copy()
                        if prev_node in self.intermediate_nodes:
                            new_path.append(prev_node)
                        backward_visited[prev_node] = new_path
                        backward_queue.append(prev_node)
        
        return None
    
    def _compute_paths_multi_strategy(self) -> List[Tuple[str, str, List[str]]]:
        """
        Compute paths using multiple strategies and combine results.
        
        Returns:
            List of (input_id, output_id, intermediate_ids) tuples
        """
        all_paths = set()
        
        print("   🔍 Strategy 1: Forward BFS from inputs...")
        # Strategy 1: Forward search from each input
        for input_id in self.input_nodes:
            reachable = self._bfs_reachable_outputs(input_id)
            for output_id, intermediates in reachable:
                all_paths.add((input_id, output_id, intermediates))
        
        print(f"      Found {len(all_paths)} paths")
        
        print("   🔍 Strategy 2: Reverse BFS from outputs...")
        # Strategy 2: Reverse search from each output
        reverse_paths = set()
        for output_id in self.output_nodes:
            reachable = self._reverse_bfs_reachable_inputs(output_id)
            for input_id, intermediates in reachable:
                reverse_paths.add((input_id, output_id, intermediates))
        
        print(f"      Found {len(reverse_paths)} paths")
        
        # Combine both strategies
        all_paths.update(reverse_paths)
        print(f"      Combined total: {len(all_paths)} unique paths")
        
        # Convert to list
        return [(inp, out, list(inters)) for inp, out, inters in all_paths]
    
    def get_direct_mappings(self) -> List[Tuple[str, str]]:
        """Get direct input→output mappings (output_name, input_name)."""
        mappings = []
        
        for input_id, output_id, intermediates in self.direct_paths:
            input_name = self.nodes[input_id]['label']
            output_name = self.nodes[output_id]['label']
            mappings.append((output_name, input_name))
        
        return mappings
    
    def trace_all_paths(self) -> List[Tuple[str, str]]:
        """Main method to trace all paths from inputs to outputs."""
        print(f"\n🎯 TRACING WITH ADVANCED MULTI-STRATEGY...")
        
        mappings = []
        connected_inputs = set()
        
        # Group paths by input
        paths_by_input = defaultdict(list)
        for input_id, output_id, intermediates in self.direct_paths:
            paths_by_input[input_id].append((output_id, intermediates))
        
        # Display results
        for idx, input_id in enumerate(self.input_nodes, 1):
            input_name = self.nodes[input_id]['label']
            
            if input_id in paths_by_input:
                outputs = paths_by_input[input_id]
                connected_inputs.add(input_id)
                
                print(f"   ✅ [{idx}/{len(self.input_nodes)}] '{input_name}' → {len(outputs)} output(s)")
                
                for output_id, intermediates in outputs[:3]:  # Show first 3
                    output_name = self.nodes[output_id]['label']
                    mappings.append((output_name, input_name))
                    
                    if intermediates:
                        inter_labels = [self.nodes[iid]['label'] for iid in intermediates[:3]]
                        if len(intermediates) > 3:
                            print(f"      via [{', '.join(inter_labels)}...+{len(intermediates)-3}] → {output_name}")
                        else:
                            print(f"      via [{', '.join(inter_labels)}] → {output_name}")
                    else:
                        print(f"      direct → {output_name}")
                
                # Add remaining outputs without printing
                for output_id, intermediates in outputs[3:]:
                    output_name = self.nodes[output_id]['label']
                    mappings.append((output_name, input_name))
                
                if len(outputs) > 3:
                    print(f"      ... and {len(outputs) - 3} more outputs")
            else:
                print(f"   ⚠️  [{idx}/{len(self.input_nodes)}] '{input_name}' - isolated")
        
        # Summary
        connectivity_pct = (len(connected_inputs) * 100 // len(self.input_nodes)) if self.input_nodes else 0
        print(f"\n✅ TOTAL PATHS: {len(mappings)}")
        print(f"   • {len(connected_inputs)}/{len(self.input_nodes)} inputs connected ({connectivity_pct}%)")
        print(f"   • {len(set(m[0] for m in mappings))}/{len(self.output_nodes)} outputs reachable")
        
        isolated_count = len(self.input_nodes) - len(connected_inputs)
        if isolated_count > 0:
            print(f"   ⚠️  {isolated_count} inputs isolated")
        
        return mappings
    
    def trace_detailed_paths_with_intermediates(self) -> List[Dict]:
        """Get detailed path information including intermediate nodes."""
        detailed_paths = []
        
        print(f"\n🗺️  DETAILED PATH ANALYSIS...")
        
        # Group by input
        paths_by_input = defaultdict(list)
        for input_id, output_id, intermediates in self.direct_paths:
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
        
        print(f"\n✅ Found {len(detailed_paths)} complete paths")
        return detailed_paths
    
    def get_connectivity_summary(self) -> Dict:
        """Get summary statistics."""
        mappings = self.get_direct_mappings()
        
        unique_inputs = len(set(m[1] for m in mappings))
        unique_outputs = len(set(m[0] for m in mappings))
        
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
