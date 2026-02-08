#!/usr/bin/env python3
"""
Script to add SIBT, AIBT, SOBT, AOBT columns to flight data
"""

from datetime import datetime, timedelta
import random

def parse_time(time_str):
    """Parse time string to datetime object"""
    try:
        return datetime.strptime(time_str, "%Y-%m-%d %H:%M")
    except:
        return None

def generate_aviation_times(boarding_time_str, flight_date):
    """Generate realistic SIBT, AIBT, SOBT, AOBT based on boarding time"""
    if not boarding_time_str or not flight_date:
        return "", "", "", ""
    
    try:
        boarding_time = parse_time(boarding_time_str)
        if not boarding_time:
            return "", "", "", ""
        
        # SOBT (Scheduled Off-Block Time) - typically 15-30 minutes after boarding
        sobt = boarding_time + timedelta(minutes=random.randint(15, 30))
        
        # AOBT (Actual Off-Block Time) - usually within 5-10 minutes of SOBT
        aobt_delay = random.choice([-5, -3, 0, 2, 5, 8, 12])  # Some flights early, some delayed
        aobt = sobt + timedelta(minutes=aobt_delay)
        
        # Flight duration based on routes (rough estimates)
        route_durations = {
            ('CCU', 'DEL'): 135,  # 2h 15m
            ('BOM', 'BLR'): 85,   # 1h 25m
            ('MAA', 'BLR'): 60,   # 1h
            ('CCU', 'BOM'): 140,  # 2h 20m
            ('CCU', 'HYD'): 105,  # 1h 45m
            ('HYD', 'DEL'): 125,  # 2h 5m
            ('HYD', 'BOM'): 80,   # 1h 20m
            ('HYD', 'MAA'): 75,   # 1h 15m
            ('DEL', 'HYD'): 125,  # 2h 5m
            ('CCU', 'BLR'): 120,  # 2h
            ('MAA', 'BOM'): 90,   # 1h 30m
            ('BLR', 'MAA'): 60,   # 1h
            ('HYD', 'BLR'): 75,   # 1h 15m
            ('MAA', 'HYD'): 75,   # 1h 15m
            ('BOM', 'MAA'): 90,   # 1h 30m
            ('BLR', 'BOM'): 85,   # 1h 25m
            ('DEL', 'BOM'): 125,  # 2h 5m
        }
        
        # Default flight duration if route not found
        duration = 90  # 1h 30m default
        
        # SIBT (Scheduled In-Block Time) - SOBT + flight duration
        sibt = sobt + timedelta(minutes=duration)
        
        # AIBT (Actual In-Block Time) - SIBT with some variation
        aibt_variation = random.choice([-8, -5, -2, 0, 3, 7, 12, 18])
        aibt = sibt + timedelta(minutes=aibt_variation)
        
        return (
            sibt.strftime("%Y-%m-%d %H:%M"),
            aibt.strftime("%Y-%m-%d %H:%M"),
            sobt.strftime("%Y-%m-%d %H:%M"),
            aobt.strftime("%Y-%m-%d %H:%M")
        )
    except Exception as e:
        print(f"Error processing times: {e}")
        return "", "", "", ""

def update_flight_data():
    """Update the flight data file with aviation times"""
    
    # Read the current data
    with open('flight_data.xlsx', 'r') as f:
        lines = f.readlines()
    
    updated_lines = []
    
    for i, line in enumerate(lines):
        line = line.strip()
        if i == 0:  # Header line already updated
            updated_lines.append(line)
            continue
            
        parts = line.split('\t')
        if len(parts) >= 11:  # Should have at least the original columns
            # Extract relevant data
            flight_date = parts[4]
            boarding_time = parts[10]  # Boarding Entry Time
            origin = parts[2]
            destination = parts[3]
            
            # Generate aviation times
            sibt, aibt, sobt, aobt = generate_aviation_times(boarding_time, flight_date)
            
            # Add the new columns
            new_line = line + f"\t{sibt}\t{aibt}\t{sobt}\t{aobt}"
            updated_lines.append(new_line)
        else:
            updated_lines.append(line)
    
    # Write back to file
    with open('flight_data.xlsx', 'w') as f:
        for line in updated_lines:
            f.write(line + '\n')
    
    print(f"✅ Updated flight data with aviation times for {len(updated_lines)-1} records")

if __name__ == "__main__":
    update_flight_data()
