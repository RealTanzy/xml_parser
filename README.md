# SVG Logic Flow Analyzer

A Streamlit-based web application that processes SVG logic flow diagrams (similar to Simulink or control flow diagrams) and extracts direct input-to-output node mappings, ignoring intermediate logic blocks.

## Features

- 📤 **SVG Upload**: Easy file upload interface for SVG logic diagrams
- 🔍 **Smart Node Detection**: Automatically identifies input and output nodes
- 🔄 **Path Tracing**: Traces all paths through the logic flow, ignoring intermediate blocks
- 📊 **Results Table**: Displays clear input-to-output mappings
- 💾 **Excel Export**: Download results as an Excel spreadsheet
- 🎨 **Visual Preview**: View uploaded SVG directly in the app

## Installation

### Prerequisites

- Python 3.8 or higher
- pip (Python package installer)

### Setup

1. **Clone or download this repository**

2. **Navigate to the project directory**
   ```bash
   cd svg_exl
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. **Start the Streamlit application**
   ```bash
   streamlit run app.py
   ```

2. **Open your browser**
   - The app will automatically open at `http://localhost:8501`
   - If not, manually navigate to the URL shown in the terminal

3. **Upload your SVG file**
   - Click the "Browse files" button
   - Select your SVG logic flow diagram
   - Wait for processing to complete

4. **View results**
   - See the input-to-output mappings in a table
   - Check statistics (total mappings, unique inputs/outputs)
   - Review debug information if needed

5. **Download results**
   - Click "Download Excel File" to save mappings as `.xlsx`

## How It Works

### 1. SVG Parsing (`svg_parser.py`)
- Parses the SVG XML structure
- Identifies text elements and shapes that represent nodes
- Classifies nodes as:
  - **Input nodes**: Labels containing "input", "in_", numbers, "_param_"
  - **Output nodes**: Labels containing "output", "out_"
  - **Intermediate nodes**: All other elements (logic blocks, switches)
- Extracts connections from lines, paths, and polylines

### 2. Graph Analysis (`graph_analyzer.py`)
- Builds a directed graph from nodes and connections
- Uses reverse breadth-first search (BFS) to trace paths
- For each output node, finds all input nodes that can reach it
- Ignores intermediate logic blocks in the final mapping

### 3. Streamlit Interface (`app.py`)
- Provides user-friendly web interface
- Handles file upload and processing
- Displays results in table format
- Generates Excel files for download

## Example Output

Given a logic flow diagram with inputs and outputs connected through logic blocks:

| Output Column | Input Column |
|--------------|--------------|
| Output_1     | Input_Param_2 |
| Output_1     | Input1       |
| Output_2     | Input_Param_3 |

## Project Structure

```
svg_exl/
├── app.py                 # Main Streamlit application
├── svg_parser.py          # SVG parsing logic
├── graph_analyzer.py      # Graph analysis and path tracing
├── requirements.txt       # Python dependencies
└── README.md             # This file
```

## Supported SVG Elements

The parser can handle:
- **Text elements**: `<text>` and `<tspan>` for node labels
- **Shapes**: `<rect>`, `<circle>`, `<ellipse>`, `<polygon>` for node representations
- **Connections**: `<line>`, `<path>`, `<polyline>` for connections between nodes

## Node Detection Patterns

### Input Nodes
- Labels containing: `input`, `in_`, `Input_Param_`
- Numbers like `1`, `2`, `<3`
- Pattern: `/\binput\b/i`, `/\bin_/`, `/^<?\s*\d+\s*$/`

### Output Nodes
- Labels containing: `output`, `out_`, `Output_`
- Pattern: `/\boutput\b/i`, `/\bout_/`

## Troubleshooting

### No nodes detected
- **Cause**: SVG text elements may use non-standard formatting
- **Solution**: Check that your SVG has readable text labels for inputs/outputs

### No connections found
- **Cause**: Connections may use unsupported SVG elements
- **Solution**: Ensure connections use `<line>`, `<path>`, or `<polyline>` elements

### Wrong node classification
- **Cause**: Node labels don't match expected patterns
- **Solution**: Modify node naming to include "input" or "output" keywords

### Mappings missing
- **Cause**: Nodes may be disconnected or too far apart spatially
- **Solution**: Check the debug information to see detected nodes and connections

## Customization

### Adjusting Node Detection

Edit `svg_parser.py`, method `_classify_node()` to add custom patterns:

```python
# Add your custom input patterns
input_patterns = [
    r'\bcustom_input\b',
    r'my_pattern',
]

# Add your custom output patterns
output_patterns = [
    r'\bcustom_output\b',
]
```

### Adjusting Connection Detection

Edit `svg_parser.py`, method `_find_nearest_node()` to change the maximum distance:

```python
max_distance = 50  # Increase for more lenient matching
```

## Dependencies

- **streamlit**: Web application framework
- **pandas**: Data manipulation and Excel export
- **openpyxl**: Excel file writing support
- **xml.etree.ElementTree**: Built-in XML parsing (no installation needed)

## License

This project is provided as-is for processing SVG logic flow diagrams.

## Contributing

Feel free to enhance the node detection patterns, add support for additional SVG elements, or improve the graph analysis algorithm.

## Support

For issues or questions:
1. Check the debug information in the Streamlit app
2. Review the detected nodes and connections
3. Verify your SVG structure matches supported formats
