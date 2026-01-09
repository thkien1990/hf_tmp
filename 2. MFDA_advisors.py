import pandas as pd
import re
import numpy as np

def clean_text(text):
    """Remove newline characters and clean text for CSV display"""
    if pd.isna(text) or not text:
        return ""
    
    # Convert to string and remove newlines, tabs, and extra spaces
    cleaned = str(text).replace('\n', ' ').replace('\r', ' ').replace('\t', ' ')
    # Remove multiple spaces
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()
    return cleaned

def parse_advisor_name(advisor_name):
    """Parse advisor name into first name and last name"""
    if pd.isna(advisor_name) or not advisor_name.strip():
        return "", ""
    
    name = clean_text(advisor_name)
    
    # Handle format: "LAST, First (Middle)" or "LAST, First"
    if ',' in name:
        parts = name.split(',', 1)
        last_name = parts[0].strip().strip('"')
        first_part = parts[1].strip().strip('"')
        
        # Remove parentheses content (middle names)
        first_part = re.sub(r'\([^)]*\)', '', first_part).strip()
        
        # Handle multiple first names
        first_names = first_part.split()
        if first_names:
            first_name = first_names[0]
        else:
            first_name = first_part
            
        return first_name, last_name
    else:
        # Fallback for names without comma
        name_parts = name.strip('"').split()
        if len(name_parts) >= 2:
            return name_parts[0], ' '.join(name_parts[1:])
        elif len(name_parts) == 1:
            return name_parts[0], ""
        else:
            return "", ""

def parse_phone_number(phone_str):
    """Parse phone number and extract area code, full number, and formatted number"""
    if pd.isna(phone_str) or not phone_str:
        return "", "", ""
    
    phone_clean = clean_text(phone_str)
    
    # Remove all non-digit characters to get raw number
    digits_only = re.sub(r'[^\d]', '', phone_clean)
    
    if len(digits_only) >= 10:
        # Extract area code (first 3 digits)
        area_code = digits_only[:3]
        
        # Full phone number (10 digits)
        if len(digits_only) >= 10:
            full_number = digits_only[:10]
            # Format as (XXX) XXX-XXXX
            formatted_number = f"({area_code}) {digits_only[3:6]}-{digits_only[6:10]}"
        else:
            full_number = digits_only
            formatted_number = phone_clean
            
        return area_code, full_number, formatted_number
    else:
        return "", digits_only, phone_clean

def parse_employment_location(location_str):
    """Parse employment location to extract address components"""
    if pd.isna(location_str) or not location_str:
        return "", "", "", "", ""
    
    location = clean_text(location_str)
    
    # Initialize variables
    address1 = ""
    address2 = ""
    city = ""
    state_province = ""
    zip_code = ""
    
    # Try to parse Canadian address format
    # Example: "77 Brenda Crescent, Toronto ON M1K 3C5 CAN"
    # Example: "4621, Boul. Saint-Laurent, Montréal QC H2T 1R2 CAN"
    parts = location.split(',')
    
    if len(parts) >= 2:
        # Handle cases where street number and street name are separated by comma
        # Check if first part is just a number (like "4621")
        first_part = parts[0].strip()
        
        # Check if first part is a unit/suite number (like "#310", "Unit 350", "Suite 100")
        if re.match(r'^(#\d+|Unit\s+\d+|Suite\s+\d+|Apt\s+\d+|\d+[A-Z]?)$', first_part, re.IGNORECASE):
            # Skip unit/suite number and use the next part as the street address
            if len(parts) >= 3:
                address1 = parts[1].strip()
                # Adjust parsing to account for skipped unit
                remaining_parts = parts[2:]
            else:
                # Fallback if not enough parts
                address1 = first_part
                remaining_parts = parts[1:]
        elif first_part.isdigit() and len(parts) >= 3:
            # Combine first two parts for the full street address (like "4621, Boul. Saint-Laurent")
            address1 = f"{first_part}, {parts[1].strip()}"
            remaining_parts = parts[2:]
        else:
            # Standard case: first part is full street address
            address1 = first_part
            remaining_parts = parts[1:]
        
        # Parse the remaining parts for city/province/postal
        if remaining_parts:
            last_part = remaining_parts[-1].strip()
            # If there are middle parts, they might be part of city or additional address info
            if len(remaining_parts) > 1:
                city_parts = remaining_parts[:-1]
                # Filter out suite/unit information and business type descriptions from city parts
                filtered_city_parts = []
                for part in city_parts:
                    part_clean = part.strip()
                    # Skip parts that are suite/unit information or business type descriptions
                    if not re.match(r'^(Suite\s+\d+|Unit\s+\d+|#\d+|Apt\s+\d+|Floor\s+\d+|\d+[A-Z]?)$', part_clean, re.IGNORECASE) and \
                       not re.match(r'.*(Business|Dealer|MFD|ID Business|Investment Dealer|Mutual Fund).*', part_clean, re.IGNORECASE):
                        filtered_city_parts.append(part_clean)
                
                if filtered_city_parts:
                    city_from_middle = ', '.join(filtered_city_parts)
                else:
                    city_from_middle = ""
            else:
                city_from_middle = ""
        else:
            last_part = ""
            city_from_middle = ""
        
        # Look for Canadian postal code pattern (e.g., "M1K 3C5")
        postal_match = re.search(r'([A-Z]\d[A-Z]\s*\d[A-Z]\d)', last_part)
        if postal_match:
            zip_code = postal_match.group(1)
            # Remove postal code and "CAN" from the string
            remaining = last_part.replace(postal_match.group(1), '').replace('CAN', '').strip()
            
            # Split remaining by spaces to get city and province
            remaining_parts = remaining.split()
            if len(remaining_parts) >= 2:
                # If we have middle parts, use them as city, otherwise use remaining
                if 'city_from_middle' in locals() and city_from_middle:
                    city = city_from_middle
                else:
                    city = ' '.join(remaining_parts[:-1])
                state_province = remaining_parts[-1]
            elif len(remaining_parts) == 1:
                if 'city_from_middle' in locals() and city_from_middle:
                    city = city_from_middle
                    state_province = remaining_parts[0]
                else:
                    city = remaining_parts[0]
        else:
            # Fallback parsing
            if 'ON ' in last_part:
                state_province = 'Ontario'
                city_part = last_part.split('ON')[0].strip()
                if city_part:
                    city = city_part
            elif 'QC ' in last_part:
                state_province = 'Quebec'
                city_part = last_part.split('QC')[0].strip()
                if city_part:
                    city = city_part
            elif 'BC ' in last_part:
                state_province = 'British Columbia'
                city_part = last_part.split('BC')[0].strip()
                if city_part:
                    city = city_part
    else:
        address1 = location
    
    return address1, address2, city, state_province, zip_code

def generate_email(first_name, last_name, firm_name):
    """Generate email address based on name and firm"""
    if not first_name or not last_name or not firm_name:
        return ""
    
    # Clean firm name for domain
    firm_clean = re.sub(r'[^a-zA-Z0-9\s]', '', firm_name.lower())
    firm_words = firm_clean.split()
    
    # Create domain base
    if len(firm_words) >= 2:
        domain_base = firm_words[0] + firm_words[1]
    elif len(firm_words) == 1:
        domain_base = firm_words[0]
    else:
        domain_base = "company"
    
    # Create email
    email = f"{first_name.lower()}.{last_name.lower()}@{domain_base}.com"
    return email

def process_mfda_advisors():
    """Main function to process the MFDA advisors CSV file"""
    
    print("Reading MFDA_advisors.csv...")
    
    try:
        # Read CSV with proper handling of multiline fields
        df = pd.read_csv('MFDA_advisors.csv', quoting=1, skipinitialspace=True)
        print(f"Total records found: {len(df)}")
        
        # Print column names for debugging
        print("Columns found:", df.columns.tolist())
        
    except Exception as e:
        print(f"Error reading CSV: {e}")
        return None
    
    # Create output data
    output_data = []
    
    for index, row in df.iterrows():
        try:
            # Parse advisor name
            first_name, last_name = parse_advisor_name(row.get('advisorName', ''))
            
            # Parse phone number
            area_code, phone_number, formatted_phone = parse_phone_number(row.get('phone_number', ''))
            
            # Parse employment location
            address1, address2, city, state_province, zip_code = parse_employment_location(row.get('employmentLocation', ''))
            
            # Get firm information
            firm_name = clean_text(row.get('Original_Firm', ''))
            
            # Generate email
            email = generate_email(first_name, last_name, firm_name)
            
            # Create record
            record = {
                'FirstName': first_name,
                'LastName': last_name,
                'Email': email,
                'AreaCode': area_code,
                'Phone': phone_number,
                'PhoneNumber': formatted_phone,
                'Extension': '',  # Not available in source data
                'Firm': firm_name,
                'Address1': address1,
                'Address2': address2,
                'City': city,
                'StateProvince': state_province if state_province else 'Ontario',  # Default to Ontario
                'Country': 'Canada',  # Based on Canadian context
                'ZipCode': zip_code,
                'JobTitle': 'Financial Advisor',  # Based on MFDA context
                'FirmDisplayName': firm_name
            }
            
            output_data.append(record)
            
            # Progress indicator
            if (index + 1) % 1000 == 0:
                print(f"Processed {index + 1} records...")
                
        except Exception as e:
            print(f"Error processing row {index}: {e}")
            continue
    
    # Create output DataFrame
    output_df = pd.DataFrame(output_data)
    
    # Remove records with empty first and last names
    output_df = output_df[(output_df['FirstName'] != '') | (output_df['LastName'] != '')]
    
    # Save to CSV
    output_filename = 'MFDA_advisors_contactdb_cad_fixed.csv'
    output_df.to_csv(output_filename, index=False)
    
    print(f"\nProcessing complete!")
    print(f"Total valid records exported: {len(output_df)}")
    print(f"Output file: {output_filename}")
    
    # Display summary statistics
    print("\n=== DATA SUMMARY ===")
    print(f"Records with FirstName: {len(output_df[output_df['FirstName'] != ''])}")
    print(f"Records with LastName: {len(output_df[output_df['LastName'] != ''])}")
    print(f"Records with Email (generated): {len(output_df[output_df['Email'] != ''])}")
    print(f"Records with Phone: {len(output_df[output_df['Phone'] != ''])}")
    print(f"Records with Address1: {len(output_df[output_df['Address1'] != ''])}")
    print(f"Records with City: {len(output_df[output_df['City'] != ''])}")
    print(f"Records with Firm: {len(output_df[output_df['Firm'] != ''])}")
    
    # Show sample of output
    print("\n=== SAMPLE OUTPUT ===")
    if len(output_df) > 0:
        print(output_df.head(5).to_string(index=False))
    
    return output_df

if __name__ == "__main__":
    try:
        result_df = process_mfda_advisors()
        if result_df is not None:
            print("\nScript completed successfully!")
        else:
            print("Script failed to process the file.")
    except Exception as e:
        print(f"Error occurred: {str(e)}")
        import traceback
        traceback.print_exc() 