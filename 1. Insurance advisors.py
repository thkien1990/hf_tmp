import pandas as pd
import re
import numpy as np

def parse_name(full_name):
    """Parse full name into first name and last name"""
    if pd.isna(full_name) or not full_name.strip():
        return "", ""
    
    # Remove extra quotes and clean the name
    name = str(full_name).strip().replace('""', '"')
    
    # Handle names with quotes
    if name.startswith('"') and name.endswith('"'):
        name = name[1:-1]
    
    # Split name parts
    name_parts = name.split()
    
    if len(name_parts) == 0:
        return "", ""
    elif len(name_parts) == 1:
        return name_parts[0], ""
    elif len(name_parts) == 2:
        return name_parts[0], name_parts[1]
    else:
        # For names with multiple parts, treat first as FirstName and rest as LastName
        first_name = name_parts[0]
        last_name = " ".join(name_parts[1:])
        return first_name, last_name

def extract_job_title(license_info, firm_name):
    """Extract job title from license information"""
    if pd.isna(license_info):
        return "Insurance Broker"
    
    license_str = str(license_info).strip()
    
    # Map license levels to job titles
    if "Level 1" in license_str:
        return "Insurance Broker - Level 1"
    elif "Level 2" in license_str:
        return "Insurance Broker - Level 2"
    elif "Level 3" in license_str:
        return "Insurance Broker - Level 3"
    elif "Acting Under Supervision" in license_str:
        return "Insurance Broker - Acting Under Supervision"
    else:
        return "Insurance Broker"

def clean_firm_name(firm_name):
    """Clean and standardize firm name"""
    if pd.isna(firm_name) or not firm_name.strip():
        return ""
    
    firm = str(firm_name).strip()
    
    # Remove extra quotes
    if firm.startswith('"') and firm.endswith('"'):
        firm = firm[1:-1]
    
    return firm

def generate_email(first_name, last_name, firm_name):
    """Generate a potential email address based on name and firm"""
    if not first_name or not last_name or not firm_name:
        return ""
    
    # Extract domain from firm name (simplified approach)
    firm_clean = re.sub(r'[^a-zA-Z0-9\s]', '', firm_name.lower())
    firm_words = firm_clean.split()
    
    if len(firm_words) >= 2:
        domain_base = firm_words[0] + firm_words[1]
    elif len(firm_words) == 1:
        domain_base = firm_words[0]
    else:
        domain_base = "company"
    
    # Create email format: first.last@domain.com
    email = f"{first_name.lower()}.{last_name.lower()}@{domain_base}.com"
    return email

def process_insurance_advisors():
    """Main function to process the insurance advisors CSV file"""
    
    # Read the CSV file
    print("Reading Insurance advisors.csv...")
    df = pd.read_csv('Insurance advisors.csv')
    
    print(f"Total records found: {len(df)}")
    
    # Create new dataframe with desired columns
    output_data = []
    
    for index, row in df.iterrows():
        # Parse name
        first_name, last_name = parse_name(row['Broker Name'])
        
        # Extract firm information
        firm_name = clean_firm_name(row['This individual is authorized to practice under: '])
        
        # Generate job title
        job_title = extract_job_title(row['License Number'], firm_name)
        
        # Generate potential email
        email = generate_email(first_name, last_name, firm_name)
        
        # Create record for output
        record = {
            'FirstName': first_name,
            'LastName': last_name,
            'Email': email,  # Generated email
            'AreaCode': '',  # Not available in source data
            'Phone': '',  # Not available in source data
            'PhoneNumber': '',  # Not available in source data
            'Extension': '',  # Not available in source data
            'Firm': firm_name,
            'Address1': '',  # Not available in source data
            'Address2': '',  # Not available in source data
            'City': '',  # Not available in source data
            'StateProvince': 'Ontario',  # Assuming Ontario based on Canadian insurance context
            'Country': 'Canada',  # Based on Canadian insurance context
            'ZipCode': '',  # Not available in source data
            'JobTitle': job_title,
            'BrokerDealerName': firm_name,
            'FirmWebsite': '',  # Not available in source data
            'Email2': '',  # Not available in source data
            'FirmDisplayName': firm_name
        }
        
        output_data.append(record)
        
        # Progress indicator
        if (index + 1) % 1000 == 0:
            print(f"Processed {index + 1} records...")
    
    # Create output DataFrame
    output_df = pd.DataFrame(output_data)
    
    # Remove records with empty first and last names
    output_df = output_df[(output_df['FirstName'] != '') | (output_df['LastName'] != '')]
    
    # Save to CSV
    output_filename = 'Insurance advisors_contactdb_cad.csv'
    output_df.to_csv(output_filename, index=False)
    
    print(f"\nProcessing complete!")
    print(f"Total valid records exported: {len(output_df)}")
    print(f"Output file: {output_filename}")
    
    # Display summary statistics
    print("\n=== DATA SUMMARY ===")
    print(f"Records with FirstName: {len(output_df[output_df['FirstName'] != ''])}")
    print(f"Records with LastName: {len(output_df[output_df['LastName'] != ''])}")
    print(f"Records with Firm: {len(output_df[output_df['Firm'] != ''])}")
    print(f"Records with Email (generated): {len(output_df[output_df['Email'] != ''])}")
    print(f"Records with JobTitle: {len(output_df[output_df['JobTitle'] != ''])}")
    
    # Show sample of output
    print("\n=== SAMPLE OUTPUT ===")
    print(output_df.head(10).to_string(index=False))
    
    return output_df

if __name__ == "__main__":
    try:
        result_df = process_insurance_advisors()
        print("\nScript completed successfully!")
    except Exception as e:
        print(f"Error occurred: {str(e)}")
        import traceback
        traceback.print_exc()