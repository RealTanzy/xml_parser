# SVG Graph Connectivity Analyzer - Command Line Tool

A robust Python script that analyzes SVG diagrams to extract end-to-end input-to-output mappings, intelligently "seeing through" intermediate blocks like switches, muxes, and logic gates.

## Overview

This tool parses SVG files containing block diagrams (similar to Simulink models) and traces connectivity from all **Input** blocks to all **Output** blocks, ignoring intermediate blocks that don't affect the final mapping.

## Features

✅ **XML/SVG Parsing**: Uses BeautifulSoup with lxml parser for robust SVG analysis  
✅ **Graph Analysis**: Leverages NetworkX for sophisticated graph traversal  
✅ **Smart Simplification**: Automatically "sees through" intermediate blocks (Switch, Mux, Demux, Goto, From, Logic, Compare)  
✅ **Excel Export**: Generates clean Excel reports with Input → Output mappings  
✅ **Detailed Logging**: Provides clear feedback about parsing and analysis steps  

## Installation

```bash
# Install required packages
pip install beautifulsoup4 lxml networkx pandas openpyxl
```

Or use the requirements file:
```bash
pip install -r requirements.txt
```

## Usage

### Command Line

```bash
python svg_analyzer.py <path_to_svg_file>
```

### Example

```bash
python svg_analyzer.py diagram.svg
```

This will:
1. Parse the SVG file
2. Build a graph of all blocks and connections
3. Simplify the graph by removing intermediate blocks
4. Find all Input → Output mappings
5. Export results to `connectivity_report.xlsx`

## SVG Structure Requirements

The script expects SVG files with the following structure:

### Blocks (Nodes)
- Represented as `<g>` (group) tags
- Must have an `id` attribute (alphanumeric string, e.g., `id="emfsgdd454jhjf"`)
- Block type specified in either:
  - `data-block-type` attribute (preferred), e.g., `data-block-type="Inport"`
  - `class` attribute (fallback), e.g., `class="Inport"`
- Optional name in `data-name` attribute, e.g., `data-name="Input_Signal_1"`

### Connections (Edges)
- Represented as `<path>` or `<line>` tags
- Must have source and target attributes:
  - `data-source-id="source_block_id"`
  - `data-target-id="target_block_id"`

### Example SVG Structure

```xml
<svg xmlns="http://www.w3.org/2000/svg">
  <!-- Input Block -->
  <g id="abc123" data-block-type="Inport" data-name="Input_1">
    <rect x="10" y="10" width="50" height="30"/>
    <text>Input_1</text>
  </g>
  
  <!-- Switch Block (will be ignored) -->
  <g id="def456" data-block-type="Switch" data-name="Switch1">
    <rect x="100" y="10" width="50" height="30"/>
  </g>
  
  <!-- Output Block -->
  <g id="ghi789" data-block-type="Outport" data-name="Output_1">
    <rect x="200" y="10" width="50" height="30"/>
    <text>Output_1</text>
  </g>
  
  <!-- Connection from Input to Switch -->
  <path data-source-id="abc123" data-target-id="def456" d="M 60,25 L 100,25"/>
  
  <!-- Connection from Switch to Output -->
  <path data-source-id="def456" data-target-id="ghi789" d="M 150,25 L 200,25"/>
</svg>
```

## Block Types

### Input Types (Sources)
- `Inport`
- `Input`
- `input`
- `InPort`

### Output Types (Destinations)
- `Outport`
- `Output`
- `output`
- `OutPort`

### Ignored Types (Intermediate Blocks)
The following block types are "seen through" during analysis:
- `Switch`
- `Mux`
- `Demux`
- `Goto`
- `From`
- `Logic`
- `Compare`
- `Relational`

You can modify the `IGNORED_BLOCK_TYPES` list in the script to add or remove types.

## Output Format

The script generates `connectivity_report.xlsx` with the following structure:

| Input Node | Output Node |
|------------|-------------|
| Input_1    | Output_1    |
| Input_2    | Output_1    |
| Input_1    | Output_2    |

## How It Works

### 1. Parsing Phase
```
📄 Parsing SVG file: diagram.svg
🔍 Found 25 block elements
✅ Added 20 nodes to graph
✅ Added 30 edges to graph

📊 Block Type Summary:
   Inport: 5
   Outport: 3
   Switch: 8
   Logic: 4
```

### 2. Simplification Phase
```
🔧 Simplifying graph (ignoring: Switch, Mux, Demux, Goto, From, Logic, Compare)
   Ignoring 12 intermediate blocks
   Keeping 8 nodes (Inputs, Outputs, etc.)
✅ Simplified graph: 8 nodes, 15 edges
```

### 3. Analysis Phase
```
🎯 Finding Input-to-Output mappings...
   Found 5 input nodes
   Found 3 output nodes
✅ Found 12 input-to-output connections

📋 Sample mappings:
   Input_1 → Output_1
   Input_2 → Output_1
   Input_1 → Output_2
   ... and 9 more
```

### 4. Export Phase
```
💾 Exporting to Excel: connectivity_report.xlsx
✅ Exported 12 mappings to connectivity_report.xlsx
   Columns: Input Node, Output Node
```

## Algorithm Details

### Graph Simplification
The script uses a "see-through" algorithm:

1. Identify all nodes to ignore (e.g., Switch, Mux)
2. For each ignored node B:
   - Find all predecessors A (nodes with edges A→B)
   - Find all successors C (nodes with edges B→C)
   - Create direct edges A→C
3. Remove ignored nodes from the graph

**Example:**
```
Before: Input_1 → Switch → Output_1
After:  Input_1 → Output_1
```

### Path Tracing
Uses NetworkX's `nx.ancestors()` to find all nodes that can reach each output, then filters for input nodes only.

## Error Handling

The script provides clear error messages:

```bash
# No SVG file provided
❌ Error: No SVG file provided

# File not found
❌ Error: File not found: diagram.svg

# No nodes found
⚠️  Warning: No nodes found in SVG file
    Make sure the SVG contains <g> tags with 'id' attributes

# No connections found
⚠️  Warning: No input-to-output connections found
    Check that your SVG has both Inport and Outport blocks connected
```

## Customization

### Adding More Ignored Block Types

Edit the `IGNORED_BLOCK_TYPES` list at the top of the script:

```python
IGNORED_BLOCK_TYPES = [
    'Switch', 'Mux', 'Demux', 'Goto', 'From',
    'Logic', 'Compare', 'Relational',
    'YourCustomType'  # Add your types here
]
```

### Changing Output File Name

Modify the `export_to_excel()` call in `main()`:

```python
export_to_excel(mappings, output_file='my_report.xlsx')
```

### Adding More Input/Output Types

Edit the `find_io_mappings()` function:

```python
# Add to input types
if block_type in ['Inport', 'Input', 'input', 'InPort', 'YourInputType']:
    input_nodes.append(node_id)

# Add to output types
elif block_type in ['Outport', 'Output', 'output', 'OutPort', 'YourOutputType']:
    output_nodes.append(node_id)
```

## Troubleshooting

### No nodes detected
- Ensure your SVG has `<g>` tags with `id` attributes
- Check that IDs are alphanumeric strings
- Verify block type is in `data-block-type` or `class` attribute

### No connections found
- Verify `<path>` or `<line>` tags have `data-source-id` and `data-target-id` attributes
- Ensure IDs in connections match block IDs exactly

### Missing mappings
- Check that input blocks have type `Inport` (or variants)
- Check that output blocks have type `Outport` (or variants)
- Verify there are actual paths connecting inputs to outputs

## Comparison with Streamlit App

This project includes two tools:

| Feature | svg_analyzer.py (CLI) | app.py (Streamlit) |
|---------|----------------------|-------------------|
| Interface | Command line | Web UI |
| SVG Parsing | BeautifulSoup (data attributes) | ElementTree (text/position) |
| Graph Analysis | NetworkX with simplification | Custom BFS algorithm |
| Visualization | None | Interactive Plotly graphs |
| Best For | Structured Simulink-style SVGs | Generic SVG diagrams |

**Use `svg_analyzer.py` when:**
- Your SVG has proper `data-block-type` and connection attributes
- You need batch processing or automation
- You want the most accurate graph analysis

**Use `app.py` when:**
- Your SVG is a generic diagram without data attributes
- You want visual feedback and interactive exploration
- You prefer a user-friendly web interface

## License

This script is provided as-is for analyzing SVG graph connectivity.
