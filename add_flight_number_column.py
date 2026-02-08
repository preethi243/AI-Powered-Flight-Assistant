#!/usr/bin/env python3
"""
Script to add Flight Number column to the Excel file
"""

import openpyxl
from datetime import datetime
import os

def generate_flight_number(airline, origin, destination):
    """Generate a realistic flight number based on airline and route"""
    
    # Airline code mapping
    airline_prefixes = {
        'SG': 'SG',  # SpiceJet
        'AI': 'AI',  # Air India
        'UK': 'UK',  # Vistara
        '6E': '6E',  # IndiGo
        'G8': 'G8'   # GoAir
    }
    
    # Route-based number generation (simplified)
    route_numbers = {
        'CCU-DEL': '401', 'DEL-CCU': '402',
        'BOM-BLR': '501', 'BLR-BOM': '502',
        'MAA-BLR': '601', 'BLR-MAA': '602',
        'CCU-BOM': '701', 'BOM-CCU': '702',
        'CCU-HYD': '801', 'HYD-CCU': '802',
        'HYD-DEL': '901', 'DEL-HYD': '902',
        'HYD-BOM': '301', 'BOM-HYD': '302',
        'CCU-BLR': '201', 'BLR-CCU': '202',
        'MAA-BOM': '101', 'BOM-MAA': '102',
        'HYD-MAA': '151', 'MAA-HYD': '152',
        'HYD-BLR': '251', 'BLR-HYD': '252',
        'DEL-BOM': '351', 'BOM-DEL': '352',
        'BLR-MAA': '451', 'MAA-BLR': '452'
    }
    
    prefix = airline_prefixes.get(airline, airline)
    route_key = f"{origin}-{destination}"
    number = route_numbers.get(route_key, '999')  # Default if route not found
    
    return f"{prefix}{number}"

def add_flight_number_column():
    """Add Flight Number column to the Excel file"""
    
    excel_file = "flight_data.xlsx"
    
    if not os.path.exists(excel_file):
        print(f"Error: {excel_file} not found!")
        return
    
    try:
        # First try to load as Excel
        try:
            workbook = openpyxl.load_workbook(excel_file)
            sheet = workbook.active
            process_excel_format(sheet, excel_file)
        except Exception as excel_error:
            print(f"Excel format failed: {excel_error}")
            print("Trying as tab-delimited text file...")
            process_text_format(excel_file)
            
    except Exception as e:
        print(f"❌ Error processing file: {e}")

def process_excel_format(sheet, excel_file):
    """Process Excel format file"""
    workbook = sheet.parent  # Get the workbook from the sheet
    
    # Find the header row
    headers = []
    for cell in sheet[1]:
        headers.append(cell.value)
    
    print(f"Current headers: {headers}")
    
    # Check if Flight Number column already exists
    if 'Flight Number' in headers:
        print("Flight Number column already exists!")
        return
    
    # Find where to insert the Flight Number column (after Airline column)
    insert_position = None
    for i, header in enumerate(headers):
        if header == 'Airline':
            insert_position = i + 2  # +2 because openpyxl uses 1-based indexing and we want after Airline
            break
    
    if insert_position is None:
        # If Airline column not found, insert after Terminal column
        for i, header in enumerate(headers):
            if header == 'Terminal':
                insert_position = i + 2
                break
    
    if insert_position is None:
        # If neither found, insert at the end
        insert_position = len(headers) + 1
    
    print(f"Inserting Flight Number column at position {insert_position}")
    
    # Insert a new column
    sheet.insert_cols(insert_position)
    
    # Add header for the new column
    sheet.cell(row=1, column=insert_position, value='Flight Number')
    
    # Get column indices for required data
    airline_col = None
    origin_col = None
    destination_col = None
    
    # Update headers list after insertion
    headers = []
    for cell in sheet[1]:
        headers.append(cell.value)
    
    for i, header in enumerate(headers):
        if header == 'Airline':
            airline_col = i + 1
        elif header == 'Origin':
            origin_col = i + 1
        elif header == 'Destination':
            destination_col = i + 1
    
    print(f"Found columns - Airline: {airline_col}, Origin: {origin_col}, Destination: {destination_col}")
    
    # Generate flight numbers for each row
    row_count = 0
    for row in range(2, sheet.max_row + 1):
        if sheet.cell(row=row, column=1).value:  # Check if row has data (first column not empty)
            airline = sheet.cell(row=row, column=airline_col).value if airline_col else 'XX'
            origin = sheet.cell(row=row, column=origin_col).value if origin_col else 'XXX'
            destination = sheet.cell(row=row, column=destination_col).value if destination_col else 'XXX'
            
            flight_number = generate_flight_number(airline, origin, destination)
            sheet.cell(row=row, column=insert_position, value=flight_number)
            row_count += 1
    
    # Save the workbook
    workbook.save(excel_file)
    print(f"✅ Successfully added Flight Number column to {row_count} rows in {excel_file}")

def process_text_format(excel_file):
    """Process tab-delimited text format file"""
    
    # Read the file
    with open(excel_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    if not lines:
        print("File is empty!")
        return
    
    # Parse headers
    headers = lines[0].strip().split('\t')
    print(f"Current headers: {headers}")
    
    # Check if Flight Number column already exists
    if 'Flight Number' in headers:
        print("Flight Number column already exists!")
        return
    
    # Find where to insert the Flight Number column (after Airline column)
    insert_position = None
    for i, header in enumerate(headers):
        if header == 'Airline':
            insert_position = i + 1  # Insert after Airline
            break
    
    if insert_position is None:
        # If Airline column not found, insert after Terminal column
        for i, header in enumerate(headers):
            if header == 'Terminal':
                insert_position = i + 1
                break
    
    if insert_position is None:
        # If neither found, insert at the end
        insert_position = len(headers)
    
    print(f"Inserting Flight Number column at position {insert_position}")
    
    # Insert Flight Number header
    headers.insert(insert_position, 'Flight Number')
    
    # Get column indices for required data
    airline_col = None
    origin_col = None
    destination_col = None
    
    for i, header in enumerate(headers):
        if header == 'Airline':
            airline_col = i
        elif header == 'Origin':
            origin_col = i
        elif header == 'Destination':
            destination_col = i
    
    print(f"Found columns - Airline: {airline_col}, Origin: {origin_col}, Destination: {destination_col}")
    
    # Process data rows
    updated_lines = ['\t'.join(headers) + '\n']
    row_count = 0
    
    for line in lines[1:]:
        if line.strip():
            values = line.strip().split('\t')
            
            # Pad values if needed
            while len(values) < len(headers) - 1:  # -1 because we added Flight Number column
                values.append('')
            
            # Get airline, origin, destination
            airline = values[airline_col] if airline_col < len(values) else 'XX'
            origin = values[origin_col] if origin_col < len(values) else 'XXX'
            destination = values[destination_col] if destination_col < len(values) else 'XXX'
            
            # Generate flight number
            flight_number = generate_flight_number(airline, origin, destination)
            
            # Insert flight number at the correct position
            values.insert(insert_position, flight_number)
            
            updated_lines.append('\t'.join(values) + '\n')
            row_count += 1
    
    # Write back to file
    with open(excel_file, 'w', encoding='utf-8') as f:
        f.writelines(updated_lines)
    
    print(f"✅ Successfully added Flight Number column to {row_count} rows in {excel_file}")
    
    # Display first few rows to verify
    print("\n📋 First 5 rows with Flight Number:")
    print("Passenger\t\tPNR\t\tRoute\t\t\tFlight Number\t\tAirline")
    print("-" * 80)
    
    for i, line in enumerate(updated_lines[1:6]):  # Show first 5 data rows
        if line.strip():
            values = line.strip().split('\t')
            pax_name = values[0] if len(values) > 0 else 'N/A'
            pnr = values[1] if len(values) > 1 else 'N/A'
            origin = values[origin_col] if origin_col < len(values) else 'N/A'
            destination = values[destination_col] if destination_col < len(values) else 'N/A'
            flight_number = values[insert_position] if insert_position < len(values) else 'N/A'
            airline = values[airline_col] if airline_col < len(values) else 'N/A'
            
            route = f"{origin}→{destination}"
            print(f"{pax_name[:15]:<15}\t{pnr}\t\t{route:<15}\t{flight_number}\t\t{airline}")

if __name__ == "__main__":
    print("🛫 Adding Flight Number column to flight_data.xlsx...")
    add_flight_number_column()
    print("✈️ Done!")
