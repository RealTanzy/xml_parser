"""
Network Visualizer Module
Creates interactive network graphs showing connections between nodes.
"""

import plotly.graph_objects as go
import networkx as nx
from typing import Dict, List, Tuple


class NetworkVisualizer:
    """Creates interactive network visualizations of node connections."""
    
    def __init__(self, nodes: Dict[str, Dict], connections: List[Dict]):
        """
        Initialize the visualizer.
        
        Args:
            nodes: Dictionary mapping node IDs to node information
            connections: List of connection dictionaries
        """
        self.nodes = nodes
        self.connections = connections
        
    def create_flow_diagram(self, highlight_mappings: List[Tuple[str, str]] = None) -> go.Figure:
        """
        Create an interactive flow diagram showing all nodes and connections.
        
        Args:
            highlight_mappings: List of (output, input) tuples to highlight
            
        Returns:
            Plotly figure object
        """
        # Create a directed graph
        G = nx.DiGraph()
        
        # Add nodes with their types
        for node_id, node_info in self.nodes.items():
            G.add_node(node_id, 
                      node_type=node_info['type'],
                      label=node_info['label'])
        
        # Add edges
        for conn in self.connections:
            if conn['from'] in G.nodes and conn['to'] in G.nodes:
                G.add_edge(conn['from'], conn['to'])
        
        # Use hierarchical layout for better visualization
        pos = self._hierarchical_layout(G)
        
        # Create edge traces
        edge_trace = self._create_edge_trace(G, pos)
        
        # Create node traces (separate for each type)
        node_traces = self._create_node_traces(G, pos)
        
        # Create the figure
        fig = go.Figure(data=[edge_trace] + node_traces)
        
        # Enhanced layout with grid and styling
        fig.update_layout(
            title={
                'text': "<b>Logic Flow Network Diagram</b>",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 24, 'color': '#2c3e50', 'family': 'Arial Black'}
            },
            showlegend=True,
            hovermode='closest',
            margin=dict(b=40, l=40, r=40, t=80),
            xaxis=dict(
                showgrid=True,
                gridwidth=1,
                gridcolor='rgba(200,200,200,0.2)',
                zeroline=False,
                showticklabels=False
            ),
            yaxis=dict(
                showgrid=True,
                gridwidth=1,
                gridcolor='rgba(200,200,200,0.2)',
                zeroline=False,
                showticklabels=False
            ),
            plot_bgcolor='#ffffff',
            paper_bgcolor='#f8f9fa',
            height=700,
            legend=dict(
                x=0.02,
                y=0.98,
                bgcolor='rgba(255,255,255,0.9)',
                bordercolor='#bdc3c7',
                borderwidth=2,
                font=dict(size=12)
            )
        )
        
        return fig
    
    def create_input_output_map(self, mappings: List[Tuple[str, str]]) -> go.Figure:
        """
        Create a simplified mind map showing only input-to-output mappings.
        
        Args:
            mappings: List of (output, input) tuples
            
        Returns:
            Plotly figure object
        """
        # Create a bipartite graph
        G = nx.Graph()
        
        # Collect unique inputs and outputs
        inputs = set()
        outputs = set()
        
        for output, input_node in mappings:
            inputs.add(input_node)
            outputs.add(output)
            G.add_edge(input_node, output)
        
        # Create bipartite layout
        pos = self._bipartite_layout(list(inputs), list(outputs))
        
        # Create edge traces with colors
        edge_traces = self._create_colored_edge_traces(G, pos, mappings)
        
        # Create node traces
        input_trace = self._create_bipartite_node_trace(
            list(inputs), pos, 'Input Nodes', '#3498db', 'circle'
        )
        output_trace = self._create_bipartite_node_trace(
            list(outputs), pos, 'Output Nodes', '#e74c3c', 'diamond'
        )
        
        # Create the figure
        fig = go.Figure(data=edge_traces + [input_trace, output_trace])
        
        # Enhanced layout
        fig.update_layout(
            title={
                'text': "<b>Input → Output Signal Mapping</b>",
                'x': 0.5,
                'xanchor': 'center',
                'font': {'size': 24, 'color': '#2c3e50', 'family': 'Arial Black'}
            },
            showlegend=True,
            hovermode='closest',
            margin=dict(b=40, l=40, r=40, t=80),
            xaxis=dict(
                showgrid=False,
                zeroline=False,
                showticklabels=False,
                range=[-1, 6]
            ),
            yaxis=dict(
                showgrid=False,
                zeroline=False,
                showticklabels=False
            ),
            plot_bgcolor='#ffffff',
            paper_bgcolor='#f8f9fa',
            height=700,
            legend=dict(
                x=0.02,
                y=0.98,
                bgcolor='rgba(255,255,255,0.9)',
                bordercolor='#bdc3c7',
                borderwidth=2,
                font=dict(size=12)
            )
        )
        
        return fig
    
    def _hierarchical_layout(self, G: nx.DiGraph) -> Dict:
        """
        Create an improved hierarchical layout with BFS-based levels.
        Inputs on left, outputs on right, intermediates positioned by graph depth.
        
        Args:
            G: NetworkX graph
            
        Returns:
            Dictionary of node positions
        """
        pos = {}
        
        # Separate nodes by type
        inputs = [n for n in G.nodes() if self.nodes[n]['type'] == 'input']
        outputs = [n for n in G.nodes() if self.nodes[n]['type'] == 'output']
        intermediates = [n for n in G.nodes() if self.nodes[n]['type'] == 'intermediate']
        
        # Calculate levels using BFS from inputs
        levels = {}
        for node in G.nodes():
            levels[node] = -1
        
        # Assign level 0 to inputs
        for node in inputs:
            levels[node] = 0
        
        # BFS to assign levels
        queue = inputs[:]
        while queue:
            current = queue.pop(0)
            current_level = levels[current]
            for neighbor in G.successors(current):
                if levels[neighbor] == -1:
                    levels[neighbor] = current_level + 1
                    queue.append(neighbor)
        
        # Assign level 4 to outputs (rightmost)
        for node in outputs:
            levels[node] = 4
        
        # Group nodes by level
        level_groups = {}
        for node, level in levels.items():
            if level not in level_groups:
                level_groups[level] = []
            level_groups[level].append(node)
        
        # Position nodes with better spacing
        for level, nodes_at_level in level_groups.items():
            y_spacing = 2.0  # Increased vertical spacing
            start_y = -(len(nodes_at_level) - 1) * y_spacing / 2
            
            for i, node in enumerate(sorted(nodes_at_level, key=lambda n: self.nodes[n]['label'])):
                x_pos = level * 2.5  # Increased horizontal spacing
                y_pos = start_y + i * y_spacing
                pos[node] = (x_pos, y_pos)
        
        return pos
    
    def _bipartite_layout(self, inputs: List[str], outputs: List[str]) -> Dict:
        """
        Create an enhanced bipartite layout with optimal spacing.
        
        Args:
            inputs: List of input node IDs
            outputs: List of output node IDs
            
        Returns:
            Dictionary of node positions
        """
        pos = {}
        
        # Calculate optimal spacing
        input_spacing = 1.8
        output_spacing = 1.8
        
        # Center inputs vertically
        input_height = (len(inputs) - 1) * input_spacing
        start_y_input = -input_height / 2
        
        # Center outputs vertically
        output_height = (len(outputs) - 1) * output_spacing
        start_y_output = -output_height / 2
        
        # Position inputs on the left
        for i, node in enumerate(sorted(inputs)):
            pos[node] = (0, start_y_input + i * input_spacing)
        
        # Position outputs on the right
        for i, node in enumerate(sorted(outputs)):
            pos[node] = (5, start_y_output + i * output_spacing)
        
        return pos
    
    def _create_edge_trace(self, G: nx.DiGraph, pos: Dict) -> go.Scatter:
        """Create enhanced edge trace with curved lines."""
        edge_x = []
        edge_y = []
        
        for edge in G.edges():
            x0, y0 = pos[edge[0]]
            x1, y1 = pos[edge[1]]
            
            # Add curved path for better visualization
            mid_x = (x0 + x1) / 2
            mid_y = (y0 + y1) / 2
            
            # Add control point for smooth curve
            edge_x.extend([x0, mid_x, x1, None])
            edge_y.extend([y0, mid_y, y1, None])
        
        edge_trace = go.Scatter(
            x=edge_x, y=edge_y,
            line=dict(width=2, color='#bdc3c7', shape='spline'),
            hoverinfo='none',
            mode='lines',
            name='Connections',
            showlegend=False,
            opacity=0.6
        )
        
        return edge_trace
    
    def _create_node_traces(self, G: nx.DiGraph, pos: Dict) -> List[go.Scatter]:
        """Create enhanced node traces with better styling."""
        traces = []
        
        # Enhanced color scheme with gradients
        type_config = {
            'input': {
                'color': '#2ecc71',  # Green for inputs
                'symbol': 'circle',
                'name': 'Input Signals',
                'size': 30
            },
            'output': {
                'color': '#e74c3c',  # Red for outputs
                'symbol': 'diamond',
                'name': 'Output Signals',
                'size': 30
            },
            'intermediate': {
                'color': '#3498db',  # Blue for logic blocks
                'symbol': 'square',
                'name': 'Logic Blocks',
                'size': 25
            }
        }
        
        for node_type, config in type_config.items():
            node_x = []
            node_y = []
            node_text = []
            hover_text = []
            
            for node in G.nodes():
                if self.nodes[node]['type'] == node_type:
                    x, y = pos[node]
                    node_x.append(x)
                    node_y.append(y)
                    label = self.nodes[node]['label']
                    node_text.append(label)
                    
                    # Enhanced hover info
                    in_degree = G.in_degree(node)
                    out_degree = G.out_degree(node)
                    hover_info = f"<b>{label}</b><br>"
                    hover_info += f"Type: {node_type.capitalize()}<br>"
                    hover_info += f"Inputs: {in_degree} | Outputs: {out_degree}"
                    hover_text.append(hover_info)
            
            if node_x:  # Only create trace if nodes of this type exist
                node_trace = go.Scatter(
                    x=node_x, y=node_y,
                    mode='markers+text',
                    text=node_text,
                    textposition="top center",
                    textfont=dict(size=10, color='#2c3e50', family='Arial Black'),
                    hoverinfo='text',
                    hovertext=hover_text,
                    marker=dict(
                        symbol=config['symbol'],
                        size=config['size'],
                        color=config['color'],
                        line=dict(width=3, color='white'),
                        opacity=0.9
                    ),
                    name=config['name']
                )
                traces.append(node_trace)
        
        return traces
    
    def _create_colored_edge_traces(self, G: nx.Graph, pos: Dict, 
                                    mappings: List[Tuple[str, str]]) -> List[go.Scatter]:
        """Create colored edge traces for input-output mappings."""
        # Color palette for different connections
        colors = ['#3498db', '#e74c3c', '#2ecc71', '#f39c12', '#9b59b6', 
                 '#1abc9c', '#e67e22', '#34495e', '#16a085', '#c0392b']
        
        edge_traces = []
        
        for idx, (output, input_node) in enumerate(mappings):
            if input_node in pos and output in pos:
                x0, y0 = pos[input_node]
                x1, y1 = pos[output]
                
                color = colors[idx % len(colors)]
                
                edge_trace = go.Scatter(
                    x=[x0, x1, None],
                    y=[y0, y1, None],
                    line=dict(width=2, color=color),
                    hoverinfo='text',
                    hovertext=f"{input_node} → {output}",
                    mode='lines',
                    showlegend=False,
                    opacity=0.7
                )
                edge_traces.append(edge_trace)
        
        return edge_traces
    
    def _create_bipartite_node_trace(self, nodes: List[str], pos: Dict, 
                                     name: str, color: str, symbol: str) -> go.Scatter:
        """Create enhanced node trace for bipartite graph."""
        node_x = []
        node_y = []
        node_text = []
        hover_text = []
        
        for node in nodes:
            if node in pos:
                x, y = pos[node]
                node_x.append(x)
                node_y.append(y)
                node_text.append(node)
                hover_text.append(f"<b>{node}</b><br>Type: {name}")
        
        text_position = "middle right" if "Input" in name else "middle left"
        
        node_trace = go.Scatter(
            x=node_x, y=node_y,
            mode='markers+text',
            text=node_text,
            textposition=text_position,
            textfont=dict(size=11, color='#2c3e50', family='Arial'),
            hoverinfo='text',
            hovertext=hover_text,
            marker=dict(
                symbol=symbol,
                size=35,
                color=color,
                line=dict(width=3, color='white'),
                opacity=0.9
            ),
            name=name
        )
        
        return node_trace
