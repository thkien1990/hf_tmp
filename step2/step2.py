#!/usr/bin/env python3
"""
Script to fix the LastName column in Insurance advisors_contactdb_cad.csv
Removes middle names and other extraneous information, keeping only the last name.
"""

import pandas as pd
import re
import logging

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

def extract_last_name(full_name):
    """
    Extract the last name from a full name string.
    
    Args:
        full_name (str): The full name string from the LastName column
        
    Returns:
        str: The extracted last name
    """
    if pd.isna(full_name) or not full_name.strip():
        return full_name
    
    # Convert to string and strip whitespace
    name = str(full_name).strip()
    
    # Remove parentheses and their contents (like nicknames)
    name = re.sub(r'\([^)]*\)', '', name).strip()
    
    # Remove dots (for middle initials like "M.")
    name = re.sub(r'\.', '', name).strip()
    
    # Split the name into parts
    name_parts = name.split()
    
    if not name_parts:
        return full_name  # Return original if we can't parse
    
    # If there's only one part, it's likely already the last name
    if len(name_parts) == 1:
        return name_parts[0]
    
    # If there are multiple parts, take the last one as the last name
    # This handles cases like "KENNETH REIDT" -> "REIDT"
    # and "M KEMPA" -> "KEMPA"
    return name_parts[-1]

def main():
    """Main function to process the CSV file."""
    
    input_file = "Insurance advisors_contactdb_cad.csv"
    output_file = "Insurance advisors_contactdb_cad_fixed.csv"
    
    try:
        logger.info(f"Reading input file: {input_file}")
        
        # Read the CSV file
        df = pd.read_csv(input_file)
        
        logger.info(f"Original dataset shape: {df.shape}")
        logger.info(f"Columns: {list(df.columns)}")
        
        # Check if LastName column exists
        if 'LastName' not in df.columns:
            logger.error("LastName column not found in the dataset")
            return
        
        # Show some examples before processing
        logger.info("Sample LastName values before processing:")
        sample_names = df['LastName'].dropna().head(10)
        for i, name in enumerate(sample_names, 1):
            logger.info(f"  {i}. '{name}'")
        
        # Apply the last name extraction
        logger.info("Processing LastName column...")
        df['LastName_Original'] = df['LastName'].copy()  # Keep original for reference
        df['LastName'] = df['LastName'].apply(extract_last_name)
        
        # Show some examples after processing
        logger.info("Sample LastName values after processing:")
        for i, (original, fixed) in enumerate(zip(sample_names, df['LastName'].head(10)), 1):
            logger.info(f"  {i}. '{original}' -> '{fixed}'")
        
        # Count how many entries were modified
        modified_count = (df['LastName_Original'] != df['LastName']).sum()
        logger.info(f"Modified {modified_count} out of {len(df)} entries")
        
        # Remove the temporary original column before saving
        df = df.drop('LastName_Original', axis=1)
        
        # Save the processed file
        logger.info(f"Saving processed file: {output_file}")
        df.to_csv(output_file, index=False)
        
        logger.info(f"Processing complete. Output saved to: {output_file}")
        logger.info(f"Final dataset shape: {df.shape}")
        
    except FileNotFoundError:
        logger.error(f"Input file '{input_file}' not found. Please check the file path.")
    except Exception as e:
        logger.error(f"An error occurred: {str(e)}")
        raise

if __name__ == "__main__":
    main()