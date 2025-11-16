"""
Streamlit application for processing SVG logic flow diagrams.
Extracts direct input-to-output node mappings from SVG files.
"""

import streamlit as st
import pandas as pd
from io import BytesIO
import xml.etree.ElementTree as ET
from bs_parser import BeautifulSoupSVGParser
from line_follower import LineFollowerAnalyzer
from line_follower_v2 import ImprovedLineFollower
from line_follower_v3 import AdvancedLineFollower
from visualizer import NetworkVisualizer


def main():
    """Main Streamlit application."""
    st.set_page_config(
        page_title="SVG Logic Flow Analyzer",
        page_icon="🔄",
        layout="wide"
    )
    
    st.title("SVG Logic Flow Diagram Analyzer")
    st.markdown("""
    Upload an SVG file containing a logic flow diagram to extract direct 
    input-to-output node mappings, ignoring intermediate logic blocks.
    """)
    
    # File upload section
    uploaded_file = st.file_uploader(
        "Upload SVG File",
        type=['svg'],
        help="Select an SVG file containing your logic flow diagram"
    )
    
    if uploaded_file is not None:
        try:
            # Read SVG content
            svg_content = uploaded_file.read().decode('utf-8')
            
            # Using BeautifulSoup XML parser (most robust)
            st.subheader("⚙️ Parser Settings")
            st.info("🔬 Using BeautifulSoup XML Parser with transform matrix handling")
            
            # Convert SVG to formatted XML for better analysis
            with st.spinner("Converting SVG to XML format..."):
                try:
                    # Parse and pretty-print XML
                    root = ET.fromstring(svg_content)
                    xml_string = ET.tostring(root, encoding='unicode', method='xml')
                    
                    # Create downloadable XML file
                    xml_buffer = BytesIO(xml_string.encode('utf-8'))
                    
                    col1, col2 = st.columns(2)
                    with col1:
                        st.download_button(
                            label="📄 Download XML Version",
                            data=xml_buffer,
                            file_name="converted_diagram.xml",
                            mime="application/xml",
                            help="Download the SVG converted to XML format for better analysis"
                        )
                    with col2:
                        st.info("💡 XML version available for download")
                    
                except Exception as e:
                    st.warning(f"Could not convert to XML: {e}")
            
            # Display the uploaded SVG
            with st.expander("View Uploaded SVG", expanded=False):
                st.components.v1.html(svg_content, height=600, scrolling=True)
            
            # Show XML structure preview
            with st.expander("🔍 XML Structure Preview", expanded=False):
                st.code(xml_string[:2000] + "..." if len(xml_string) > 2000 else xml_string, language="xml")
            
            # Parse SVG and analyze
            with st.spinner("Processing SVG file..."):
                # Parse the SVG to extract nodes and connections
                parser = BeautifulSoupSVGParser()
                
                # Create debug log capture
                debug_logs = []
                
                nodes, connections = parser.parse_svg(svg_content)
                
                # Show what was detected
                input_nodes = [n for n in nodes.values() if n['type'] == 'input']
                output_nodes = [n for n in nodes.values() if n['type'] == 'output']
                intermediate_nodes = [n for n in nodes.values() if n['type'] == 'intermediate']
                
                st.success(f"✓ Found {len(nodes)} total nodes: {len(input_nodes)} inputs, {len(output_nodes)} outputs, {len(intermediate_nodes)} intermediate, {len(connections)} connections")
                
                # Debug Panel - Always show for troubleshooting
                with st.expander("🐛 Debug Logs - Detection Logic", expanded=True):
                    st.markdown("### Node Detection Analysis")
                    
                    # Show all detected nodes with classification reasons
                    st.markdown("#### All Detected Nodes:")
                    debug_df = pd.DataFrame([
                        {
                            'Label': n['label'],
                            'Type': n['type'],
                            'Has Underscore': '_' in n['label'],
                            'Has Mixed Case': any(c.isupper() for c in n['label']) and any(c.islower() for c in n['label']),
                            'Length': len(n['label']),
                            'Has Letters': any(c.isalpha() for c in n['label']),
                            'Is Numeric': n['label'].replace('.', '').replace('-', '').isdigit(),
                            'Position': f"({round(n['x'], 1)}, {round(n['y'], 1)})"
                        }
                        for n in nodes.values()
                    ])
                    st.dataframe(debug_df, use_container_width=True)
                    
                    st.markdown("#### Classification Logic Applied:")
                    st.code("""
1. EXCLUDE pure numeric nodes (e.g., "1", "2", "0.05")
2. REQUIRE at least one letter (alphanumeric)
3. CLASSIFY long names (>5 chars) with underscores or mixed case:
   - Contains 'Rtm', 'Out', 'Result', 'Req', 'Resp', 'Led' → OUTPUT
   - Contains 'UsrIf', 'If_', 'Sig', 'Param' → INPUT
   - Otherwise with underscore/mixed case → INPUT
4. Pattern matching for explicit keywords
5. All others → INTERMEDIATE
                    """, language="text")
                    
                    st.markdown("#### Input Nodes Detection:")
                    if input_nodes:
                        for node in input_nodes[:15]:
                            reasons = []
                            label = node['label']
                            if '_' in label:
                                reasons.append("has underscore")
                            if any(c.isupper() for c in label) and any(c.islower() for c in label):
                                reasons.append("has mixed case")
                            if len(label) > 5:
                                reasons.append("long name")
                            if any(kw in label.lower() for kw in ['usrif', 'if_', 'sig', 'param', 'input']):
                                reasons.append("keyword match")
                            
                            st.text(f"✓ {label} → INPUT [{', '.join(reasons)}]")
                        if len(input_nodes) > 15:
                            st.text(f"... and {len(input_nodes) - 15} more")
                    else:
                        st.warning("❌ No input nodes detected!")
                    
                    st.markdown("#### Output Nodes Detection:")
                    if output_nodes:
                        for node in output_nodes[:15]:
                            reasons = []
                            label = node['label']
                            if any(kw in label.lower() for kw in ['rtm', 'out', 'result', 'req', 'resp', 'led']):
                                reasons.append("keyword match")
                            if '_' in label:
                                reasons.append("has underscore")
                            if any(c.isupper() for c in label) and any(c.islower() for c in label):
                                reasons.append("has mixed case")
                            
                            st.text(f"✓ {label} → OUTPUT [{', '.join(reasons)}]")
                        if len(output_nodes) > 15:
                            st.text(f"... and {len(output_nodes) - 15} more")
                    else:
                        st.warning("❌ No output nodes detected!")
                    
                    st.markdown("#### Connection Analysis:")
                    st.write(f"**Total Connections Found:** {len(connections)}")
                    if connections:
                        connection_types = {}
                        for conn in connections:
                            conn_type = conn.get('type', 'unknown')
                            connection_types[conn_type] = connection_types.get(conn_type, 0) + 1
                        
                        st.write("**By Type:**")
                        for conn_type, count in connection_types.items():
                            st.text(f"  • {conn_type}: {count}")
                        
                        st.write("**Sample Connections:**")
                        for i, conn in enumerate(connections[:10], 1):
                            from_label = nodes.get(conn['from'], {}).get('label', conn['from'])
                            to_label = nodes.get(conn['to'], {}).get('label', conn['to'])
                            conn_type = conn.get('type', 'signal_mapping')
                            st.text(f"  {i}. {from_label} → {to_label} [{conn_type}]")
                        if len(connections) > 10:
                            st.text(f"  ... and {len(connections) - 10} more")
                    else:
                        st.error("❌ No connections detected!")
                        st.info("💡 Tip: Try the other parser or check if your SVG has line/path elements")
                    
                    st.markdown("#### Recommendations:")
                    if len(input_nodes) == 0:
                        st.warning("⚠️ No input nodes found. Your signal names might not match the detection patterns.")
                        st.info("Expected patterns: names with underscores (Input_Param_2_P), camelCase (CmmUsrIf), or keywords (input, param, sig)")
                    if len(output_nodes) == 0:
                        st.warning("⚠️ No output nodes found. Your signal names might not match the detection patterns.")
                        st.info("Expected patterns: names containing 'Rtm', 'Out', 'Result', 'Req', 'Resp', 'Led'")
                    if len(connections) == 0:
                        st.error("⚠️ No connections found. The parser cannot trace paths without connections.")
                        st.info("💡 Try switching to the other parser type or ensure your SVG has visible line/path elements")
                    
                    st.markdown("#### Intermediate Nodes (Will be ignored in path tracing):")
                    if intermediate_nodes:
                        st.write(f"**{len(intermediate_nodes)} intermediate nodes will be treated as pass-throughs:**")
                        intermediate_labels = [n['label'] for n in intermediate_nodes[:20]]
                        st.text(", ".join(intermediate_labels))
                        if len(intermediate_nodes) > 20:
                            st.text(f"... and {len(intermediate_nodes) - 20} more")
                        st.info("ℹ️ These nodes connect inputs to outputs but won't appear in final mappings")
                    else:
                        st.success("✓ No intermediate nodes - all nodes are classified as inputs or outputs")

                
                # Show detected nodes for debugging
                with st.expander("🔍 Detected Nodes", expanded=True):
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.write("**Input Nodes:**")
                        if input_nodes:
                            for node in input_nodes:
                                st.write(f"• {node['label']}")
                        else:
                            st.warning("No input nodes detected")
                    
                    with col2:
                        st.write("**Output Nodes:**")
                        if output_nodes:
                            for node in output_nodes:
                                st.write(f"• {node['label']}")
                        else:
                            st.warning("No output nodes detected")
                    
                    with col3:
                        st.write("**All Nodes Found:**")
                        st.write(f"Total: {len(nodes)}")
                        if nodes:
                            # Show first 10 nodes with their labels
                            node_list = list(nodes.values())[:10]
                            for node in node_list:
                                st.text(f"{node['label']} [{node['type']}]")
                            if len(nodes) > 10:
                                st.text(f"... and {len(nodes) - 10} more")
                
                # Show connection info
                st.info(f"📡 Found {len(connections)} connections between nodes")
                
                # Show connection details for debugging
                if connections:
                    with st.expander("📊 Connection Details", expanded=False):
                        st.write(f"**Total Connections:** {len(connections)}")
                        # Show first 10 connections
                        for i, conn in enumerate(connections[:10], 1):
                            from_label = nodes.get(conn['from'], {}).get('label', conn['from'])
                            to_label = nodes.get(conn['to'], {}).get('label', conn['to'])
                            conn_type = conn.get('type', 'signal_mapping')
                            st.text(f"{i}. {from_label} → {to_label} [{conn_type}]")
                        if len(connections) > 10:
                            st.text(f"... and {len(connections) - 10} more")
                
                # Use Line Follower approach for path tracing
                st.subheader("🔍 Path Tracing Analysis")
                
                # Let user choose tracing algorithm
                st.info("🔍 Choose Path Tracing Algorithm:")
                algorithm = st.radio(
                    "Select Algorithm",
                    options=["V3 - Advanced Multi-Strategy (Best)", "V2 - Transparent Intermediates", "V1 - Full Path Tracking"],
                    help="V3 uses bidirectional search and multiple strategies for maximum connectivity"
                )
                
                # Capture the line follower output
                import sys
                from io import StringIO
                
                # Redirect stdout to capture print statements
                old_stdout = sys.stdout
                sys.stdout = captured_output = StringIO()
                
                if "V3" in algorithm:
                    st.success("🚀 Using Advanced Line Follower V3 - Multi-Strategy (Bidirectional + Forward + Reverse BFS)")
                    analyzer = AdvancedLineFollower(nodes, connections)
                elif "V2" in algorithm:
                    st.success("🚀 Using Improved Line Follower V2 - Transparent Intermediates")
                    analyzer = ImprovedLineFollower(nodes, connections)
                else:
                    st.info("📊 Using Standard Line Follower V1 - Full Path Tracking")
                    analyzer = LineFollowerAnalyzer(nodes, connections)
                
                # Trace all paths from inputs to outputs
                mappings = analyzer.trace_all_paths()
                
                # Get the captured output
                trace_logs = captured_output.getvalue()
                sys.stdout = old_stdout
                
                # Show trace logs
                if trace_logs:
                    with st.expander("🔍 Path Tracing Logs", expanded=False):
                        st.code(trace_logs, language="text")
                
                # Get detailed path information (use existing method)
                detailed_paths = []
                try:
                    if hasattr(analyzer, 'trace_detailed_paths_with_intermediates'):
                        detailed_paths = analyzer.trace_detailed_paths_with_intermediates()
                except Exception as e:
                    st.warning(f"Could not generate detailed paths: {e}")
                
                # Display detailed path visualization
                if detailed_paths:
                    with st.expander("🗺️ Detailed Path Flows (with Intermediates)", expanded=True):
                        st.markdown("### Complete Path Tracing")
                        st.info(f"Found {len(detailed_paths)} complete paths from inputs to outputs")
                        
                        # Group by input
                        from collections import defaultdict
                        paths_by_input = defaultdict(list)
                        for path in detailed_paths:
                            paths_by_input[path['input']].append(path)
                        
                        # Display each input's paths
                        for input_name, input_paths in paths_by_input.items():
                            st.markdown(f"**🟢 INPUT: `{input_name}`** → {len(input_paths)} path(s)")
                            for path in input_paths:
                                # Build path visualization
                                path_text = f"   `{input_name}`"
                                if path['intermediates']:
                                    for inter in path['intermediates']:
                                        path_text += f" → 🟦`[{inter['label']}]`"
                                path_text += f" → 🔴`{path['output']}`"
                                
                                st.markdown(path_text)
                                
                                # Show path details
                                if len(path['path']) > 2:
                                    st.caption(f"   ↳ Path length: {path['path_length']} hops through {len(path['intermediates'])} intermediate node(s)")
                            st.markdown("---")
                
                # If no mappings found through line following, create fallback
                if not mappings and input_nodes and output_nodes:
                    st.warning("No connected paths found. Creating all possible input-output pairs as fallback.")
                    mappings = []
                    for output_node in output_nodes:
                        for input_node in input_nodes:
                            mappings.append((output_node['label'], input_node['label']))
                
                # Get connectivity summary
                if mappings:
                    summary = analyzer.get_connectivity_summary()
                    
                    col1, col2, col3, col4 = st.columns(4)
                    with col1:
                        st.metric("Total Paths", summary['total_mappings'])
                    with col2:
                        st.metric("Active Inputs", summary['inputs_with_outputs'])
                    with col3:
                        st.metric("Connected Outputs", summary['outputs_with_inputs'])
                    with col4:
                        st.metric("Avg Path Length", f"{summary['avg_path_length']:.1f}")
                
                # Always create Excel file with all available data
                excel_buffer = BytesIO()
                with pd.ExcelWriter(excel_buffer, engine='openpyxl') as writer:
                    # Sheet 1: Input-Output Mappings
                    if mappings:
                        df_mappings = pd.DataFrame(mappings, columns=['Output Column', 'Input Column'])
                        df_mappings.to_excel(writer, index=False, sheet_name='Input-Output Mappings')
                    else:
                        # Create empty sheet with headers
                        df_mappings = pd.DataFrame(columns=['Output Column', 'Input Column'])
                        df_mappings.to_excel(writer, index=False, sheet_name='Input-Output Mappings')
                    
                    # Sheet 2: Detailed Paths
                    if detailed_paths:
                        df_paths = pd.DataFrame([
                            {
                                'Input': p['input'],
                                'Output': p['output'],
                                'Path Length': p['path_length'],
                                'Complete Path': ' → '.join(p['path']),
                                'Intermediate Nodes': ', '.join([inter['label'] for inter in p.get('intermediates', [])]) if p.get('intermediates') else 'Direct'
                            }
                            for p in detailed_paths
                        ])
                        df_paths.to_excel(writer, index=False, sheet_name='Detailed Paths')
                    
                    # Sheet 3: All Detected Nodes
                    df_nodes = pd.DataFrame([
                        {
                            'Node Label': n['label'],
                            'Node Type': n['type'],
                            'X Position': round(n['x'], 2),
                            'Y Position': round(n['y'], 2)
                        }
                        for n in nodes.values()
                    ])
                    df_nodes.to_excel(writer, index=False, sheet_name='Detected Nodes')
                    
                    # Sheet 4: Connections
                    if connections:
                        df_connections = pd.DataFrame(connections)
                        df_connections.to_excel(writer, index=False, sheet_name='Connections')
                
                excel_buffer.seek(0)
                
                if mappings:
                    # Create DataFrame for display
                    df = pd.DataFrame(mappings, columns=['Output Column', 'Input Column'])
                    
                    # Display results
                    st.subheader("📊 Direct Input-to-Output Mappings")
                    st.dataframe(df, use_container_width=True)
                    
                    # Show detailed path information
                    with st.expander("🛤️ Detailed Path Traces", expanded=False):
                        if detailed_paths:
                            st.markdown("**Complete paths showing all intermediate nodes:**")
                            for i, path_info in enumerate(detailed_paths[:20], 1):  # Show first 20
                                path_str = " → ".join(path_info['path'])
                                st.markdown(f"{i}. **{path_info['input']}** → **{path_info['output']}**")
                                st.text(f"   Path: {path_str}")
                                st.text(f"   Length: {path_info['path_length']} connections")
                                intermediates = path_info.get('intermediates', [])
                                if intermediates:
                                    intermediate_labels = [inter['label'] if isinstance(inter, dict) else str(inter) for inter in intermediates]
                                    st.text(f"   Via: {', '.join(intermediate_labels)}")
                                st.markdown("---")
                            
                            if len(detailed_paths) > 20:
                                st.info(f"Showing 20 of {len(detailed_paths)} paths. Download Excel for complete data.")
                        else:
                            st.info("No detailed path information available")
                    
                    # Statistics
                    col1, col2, col3 = st.columns(3)
                    with col1:
                        st.metric("Total Mappings", len(df))
                    with col2:
                        st.metric("Unique Outputs", df['Output Column'].nunique())
                    with col3:
                        st.metric("Unique Inputs", df['Input Column'].nunique())
                    
                    # Visualization Section
                    st.subheader("🔗 Network Visualizations")
                    
                    viz = NetworkVisualizer(nodes, connections)
                    
                    # Create tabs for different visualizations
                    viz_tab1, viz_tab2 = st.tabs(["Input-Output Mind Map", "Full Flow Diagram"])
                    
                    with viz_tab1:
                        st.markdown("**Simplified view showing only input-to-output connections**")
                        mindmap_fig = viz.create_input_output_map(mappings)
                        st.plotly_chart(mindmap_fig, use_container_width=True)
                    
                    with viz_tab2:
                        st.markdown("**Complete view including all intermediate nodes and logic blocks**")
                        flow_fig = viz.create_flow_diagram()
                        st.plotly_chart(flow_fig, use_container_width=True)
                    
                    # Export to Excel
                    st.subheader("💾 Download Results")
                    st.download_button(
                        label="📥 Download Excel File",
                        data=excel_buffer,
                        file_name="svg_input_output_mappings.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        help="Excel file contains: Input-Output Mappings, Detailed Paths, Detected Nodes, and Connections"
                    )
                    
                    # Optional: Show debug information
                    with st.expander("🔧 All Detected Nodes (Debug)", expanded=False):
                        st.write("**All Nodes with Classifications:**")
                        debug_df = pd.DataFrame([
                            {
                                'Label': n['label'],
                                'Type': n['type'],
                                'X': round(n['x'], 1),
                                'Y': round(n['y'], 1)
                            }
                            for n in nodes.values()
                        ])
                        st.dataframe(debug_df, use_container_width=True)
                        st.write("**Raw Connections:**")
                        st.json(connections)
                else:
                    st.warning("⚠️ No input-to-output mappings found in the SVG file.")
                    st.info("The Excel file still contains all detected nodes and connections for your review.")
                    
                    # Still provide download even without mappings
                    st.subheader("💾 Download Results")
                    st.download_button(
                        label="📥 Download Excel File (Nodes & Connections)",
                        data=excel_buffer,
                        file_name="svg_detected_nodes.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        help="Excel file contains: Detected Nodes and Connections"
                    )
        
        except Exception as e:
            st.error(f"❌ Error processing SVG file: {str(e)}")
            with st.expander("View Error Details"):
                st.exception(e)
    
    else:
        # Instructions when no file is uploaded
        st.info("👆 Please upload an SVG file to begin analysis")
        
        with st.expander("ℹ️ How it works"):
            st.markdown("""
            ### Processing Steps:
            1. **Upload** your SVG logic flow diagram
            2. **Parse** the SVG to identify nodes and connections
            3. **Analyze** the graph to trace paths from inputs to outputs
            4. **Extract** direct mappings, ignoring intermediate logic blocks
            5. **Download** results as an Excel file
            
            ### Expected SVG Structure:
            - Input nodes: Labels containing "input", "in_", or similar patterns
            - Output nodes: Labels containing "output", "out_", or similar patterns
            - Connections: Lines/paths connecting nodes
            """)


if __name__ == "__main__":
    main()
