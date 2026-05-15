#!/usr/bin/env python3
"""
Extract column 2 and the second integer from column 7 from a tab-separated file.
"""

import re

def extract_data(input_file, output_file):
    """
    Extract column 2 and the second value from column 7 (list of integers).
    
    Args:
        input_file: Path to input text file
        output_file: Path to output text file
    """
    with open(input_file, 'r', encoding='utf-8') as infile, \
         open(output_file, 'w', encoding='utf-8') as outfile:
        
        # Write header (optional - remove if not needed)
        outfile.write("Column2\tColumn7_2ndValue\n")
        
        for line_num, line in enumerate(infile, 1):
            line = line.strip()
            if not line:  # Skip empty lines
                continue
            
            # Split by tab
            columns = line.split('\t')
            
            # Check if we have at least 7 columns
            if len(columns) < 7:
                print(f"Warning: Line {line_num} has only {len(columns)} columns, skipping")
                continue
            
            # Column 2 (index 1 in zero-based indexing)
            col2 = columns[1]
            
            # Column 7 (index 6 in zero-based indexing)
            col7 = columns[7]
            
            # Extract the second integer from the list (e.g., {11269,11201,...})
            # Remove curly braces and split by commas
            col7_clean = col7.strip('{}')
            integers = col7_clean.split(',')
            
            if len(integers) >= 2:
                second_value = integers[1].strip()
                # Write to output file
                outfile.write(f"{col2}\t{second_value}\n")
            else:
                print(f"Warning: Line {line_num} column 7 has fewer than 2 integers: {col7}")
    
    print(f"Extraction complete! Output saved to: {output_file}")

# Alternative version using regex for more robust parsing
def extract_data_regex(input_file, output_file):
    """
    Extract using regex for more robust parsing of column 7.
    """
    with open(input_file, 'r', encoding='utf-8') as infile, \
         open(output_file, 'w', encoding='utf-8') as outfile:
        
        # Write header (optional - remove if not needed)
        outfile.write("Column2\tColumn7_2ndValue\n")
        
        for line_num, line in enumerate(infile, 1):
            line = line.strip()
            if not line:
                continue
            
            columns = line.split('\t')
            
            if len(columns) < 8:
                print(f"Warning: Line {line_num} has only {len(columns)} columns, skipping")
                continue
            
            col2 = columns[1]
            col7 = columns[7]
            
            # Use regex to find all integers in the curly braces
            match = re.search(r'\{([^}]+)\}', col7)
            if match:
                integers_str = match.group(1)
                integers = [int(x.strip()) for x in integers_str.split(',')]
                
                if len(integers) >= 2:
                    outfile.write(f"{col2}\t{integers[1]}\n")
                else:
                    print(f"Warning: Line {line_num} column 7 has fewer than 2 integers: {col7}")
            else:
                print(f"Warning: Line {line_num} cannot parse column 7: {col7}")

if __name__ == "__main__":
    # Specify your input and output files
    input_filename = "original_index.txt"  # Change to your input file name
    output_filename = "extracted_data.txt"
    
    # Use the simple version
    extract_data(input_filename, output_filename)
    
    # Or use the regex version (more robust)
    # extract_data_regex(input_filename, output_filename)