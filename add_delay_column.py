#!/usr/bin/env python3

import openpyxl
from datetime import datetime
import os

def add_delay_column():
    """Add delay calculation column to the Excel file"""
    
    # Load the workbook
    workbook_path = "flight_data.xlsx"
    
    if not os.path.exists(workbook_path):
        print(f"Error: {workbook_path} not found!")
        return
    
    try:
        # First, try to read as text file since it's tab-delimited
        with open(workbook_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        if not lines:
            print("Error: File is empty!")
            return
        
        # Parse headers and add new column
        headers = lines[0].strip().split('\t')
        
        # Check if delay column already exists
        if 'Delay Minutes' in headers:
            print("Delay Minutes column already exists!")
            return
        
        # Add the new column header
        headers.append('Delay Minutes')
        
        # Process data rows
        processed_lines = []
        processed_lines.append('\t'.join(headers) + '\n')
        
        for i, line in enumerate(lines[1:], 2):  # Start from line 2 (after header)
            if not line.strip():
                continue
                
            values = line.strip().split('\t')
            
            # Ensure we have enough columns
            while len(values) < len(headers) - 1:  # -1 because we added delay column
                values.append('')
            
            # Calculate delay
            delay_minutes = calculate_delay(values, headers)
            values.append(str(delay_minutes))
            
            processed_lines.append('\t'.join(values) + '\n')
            print(f"Line {i}: Added delay {delay_minutes} minutes")
        
        # Write back to file
        with open(workbook_path, 'w', encoding='utf-8') as f:
            f.writelines(processed_lines)
        
        print(f"\n✅ Successfully added 'Delay Minutes' column to {workbook_path}")
        print(f"📊 Processed {len(processed_lines)-1} passenger records")
        
    except Exception as e:
        print(f"Error processing file: {e}")

def calculate_delay(values, headers):
    """Calculate delay in minutes between SOBT and AOBT"""
    try:
        # Find SOBT and AOBT column indices
        sobt_idx = headers.index('SOBT') if 'SOBT' in headers else -1
        aobt_idx = headers.index('AOBT') if 'AOBT' in headers else -1
        
        if sobt_idx == -1 or aobt_idx == -1:
            return 0
        
        if sobt_idx >= len(values) or aobt_idx >= len(values):
            return 0
            
        sobt_str = values[sobt_idx].strip()
        aobt_str = values[aobt_idx].strip()
        
        if not sobt_str or not aobt_str:
            return 0
        
        # Parse timestamps
        sobt = datetime.strptime(sobt_str, "%Y-%m-%d %H:%M")
        aobt = datetime.strptime(aobt_str, "%Y-%m-%d %H:%M")
        
        # Calculate delay in minutes
        delay_seconds = (aobt - sobt).total_seconds()
        delay_minutes = int(delay_seconds / 60)
        
        return delay_minutes
        
    except Exception as e:
        print(f"Error calculating delay: {e}")
        return 0

def show_delay_summary():
    """Show summary of delays after adding the column"""
    workbook_path = "flight_data.xlsx"
    
    try:
        with open(workbook_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        if not lines:
            return
            
        headers = lines[0].strip().split('\t')
        delay_idx = headers.index('Delay Minutes') if 'Delay Minutes' in headers else -1
        
        if delay_idx == -1:
            print("Delay column not found!")
            return
        
        delays = []
        on_time = 0
        early = 0
        delayed = 0
        
        for line in lines[1:]:
            if not line.strip():
                continue
            values = line.strip().split('\t')
            if delay_idx < len(values):
                try:
                    delay = int(values[delay_idx])
                    delays.append(delay)
                    
                    if delay <= 5:  # On time (within 5 minutes)
                        on_time += 1
                    elif delay < 0:  # Early
                        early += 1
                    else:  # Delayed
                        delayed += 1
                except:
                    pass
        
        if delays:
            avg_delay = sum(delays) / len(delays)
            max_delay = max(delays)
            min_delay = min(delays)
            
            print(f"\n📈 **Delay Analysis Summary:**")
            print(f"✅ On-time flights (≤5 min): {on_time}")
            print(f"🔴 Delayed flights (>5 min): {delayed}")
            print(f"🟢 Early flights (<0 min): {early}")
            print(f"⏱️  Average delay: {avg_delay:.1f} minutes")
            print(f"📊 Max delay: {max_delay} minutes")
            print(f"📊 Min delay: {min_delay} minutes")
            
            # Show most delayed flights
            print(f"\n🚨 **Most Delayed Flights:**")
            with open(workbook_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()
            
            passenger_delays = []
            pax_idx = headers.index('Pax Name') if 'Pax Name' in headers else 0
            route_origin = headers.index('Origin') if 'Origin' in headers else -1
            route_dest = headers.index('Destination') if 'Destination' in headers else -1
            
            for line in lines[1:]:
                if not line.strip():
                    continue
                values = line.strip().split('\t')
                if delay_idx < len(values):
                    try:
                        delay = int(values[delay_idx])
                        passenger = values[pax_idx] if pax_idx < len(values) else 'Unknown'
                        route = f"{values[route_origin]}→{values[route_dest]}" if route_origin != -1 and route_dest != -1 and route_origin < len(values) and route_dest < len(values) else 'Unknown'
                        passenger_delays.append((passenger, route, delay))
                    except:
                        pass
            
            # Show top 5 most delayed
            passenger_delays.sort(key=lambda x: x[2], reverse=True)
            for i, (passenger, route, delay) in enumerate(passenger_delays[:5], 1):
                print(f"{i}. {passenger} ({route}): +{delay} minutes")
        
    except Exception as e:
        print(f"Error showing summary: {e}")

if __name__ == "__main__":
    print("🛫 Adding Delay Minutes column to flight_data.xlsx...")
    add_delay_column()
    show_delay_summary()
