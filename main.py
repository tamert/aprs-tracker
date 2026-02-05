#!/usr/bin/env python
#-*-coding:utf-8-*-
import os
import math
import time
import json
import socket
import requests 
import aprslib
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

# Constants
CALLSIGN = os.getenv('APRS_CALLSIGN', 'TA3KOD')
PASSCODE = os.getenv('APRS_PASS', '23468')
SERVER = os.getenv('APRS_SERVER', 'euro.aprs2.net')
PORT = int(os.getenv('APRS_PORT', 14580))

def lat_to_aprs(lat_deg, lat_min, lat_sec, hemi):
    """Converts degrees, minutes, seconds to APRS DDMM.mmN format."""
    total_min = lat_min + (lat_sec / 60.0)
    return f"{lat_deg:02d}{total_min:05.2f}{hemi}"

def lng_to_aprs(lng_deg, lng_min, lng_sec, hemi):
    """Converts degrees, minutes, seconds to APRS DDDMM.mmE format."""
    total_min = lng_min + (lng_sec / 60.0)
    return f"{lng_deg:03d}{total_min:05.2f}{hemi}"

def send_aprs_packet(packet):
    """Helper to send a raw APRS packet."""
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            s.settimeout(10)
            s.connect((SERVER, PORT))
            login = f'user {CALLSIGN} pass {PASSCODE} vers TRACBARTIN 0.1\n'
            s.send(login.encode('utf-8'))
            s.send(f"{packet}\n".encode('utf-8'))
            print(f"Sent: {packet}")
    except Exception as e:
        print(f"Connection Error: {e}")

# Weather Cache Variables
weather_cache = {
    'temp': None,
    'last_updated': 0
}
CACHE_DURATION = 3600  # 1 hour in seconds

def get_izmir_weather():
    """Fetches weather for Izmir using Open-Meteo with caching."""
    global weather_cache
    current_time = time.time()
    
    # Return cache if still valid
    if weather_cache['temp'] is not None and (current_time - weather_cache['last_updated'] < CACHE_DURATION):
        return weather_cache['temp']
    
    try:
        # Izmir coords: 38.41, 27.12
        url = "https://api.open-meteo.com/v1/forecast?latitude=38.41&longitude=27.12&current_weather=true"
        r = requests.get(url, timeout=10)
        if r.status_code == 200:
            data = r.json()
            temp = data['current_weather']['temperature']
            weather_cache['temp'] = temp
            weather_cache['last_updated'] = current_time
            print(f"Weather updated: {temp}°C")
            return temp
    except Exception as e:
        print(f"Weather Fetch Error: {e}")
    
    return weather_cache['temp'] # Return old cache if request fails

def locale(lat, lng, separator='/'):
    """Legacy helper for static objects."""
    def dd_to_dms(val, length):
        abs_val = abs(val)
        d = math.floor(abs_val)
        m = (abs_val - d) * 60.0
        return f"{d:0{length}d}{m:05.2f}"
    
    hemi_lat = 'N' if lat >= 0 else 'S'
    hemi_lng = 'E' if lng >= 0 else 'W'
    return f"{dd_to_dms(lat, 2)}{hemi_lat}{separator}{dd_to_dms(lng, 3)}{hemi_lng}"

def main():
    # User coords: 38°32'22.2"N 27°02'26.5"E
    lat_str = lat_to_aprs(38, 32, 22.2, 'N')
    lng_str = lng_to_aprs(27, 2, 26.5, 'E')
    
    # APRS Symbol: /S is Satellite
    symbol_table = '/'
    symbol_code = 'S' # Satellite
    
    comment = "TA3KOD Taero - 73"
    tracker_packet = f"{CALLSIGN}>APRS,TCPIP*:!{lat_str}{symbol_table}{lng_str}{symbol_code}{comment}"

    print(f"Starting TA3KOD Tracker on {SERVER}:{PORT}")
    
    # Support for single run (useful for GitHub Actions)
    run_once = os.getenv('RUN_ONCE', 'False').lower() == 'true'

    while True:
        try:
            # 1. Send Main Tracker Position
            send_aprs_packet(tracker_packet)
            
            # 2. Static Objects (Disabled for now)
            # ... (omitted static objects code)

            # 3. Send Weather
            temp = get_izmir_weather()
            if temp is not None:
                status_msg = f"{CALLSIGN}>APRS,TCPIP*:>  Izmir Sicaklik: {temp}°C"
                send_aprs_packet(status_msg)

            if run_once:
                print("Single run completed. Exiting.")
                break

            print("Waiting 10 minutes for next update...")
            time.sleep(600)


            
        except KeyboardInterrupt:
            print("\nStopped by user.")
            break
        except Exception as e:
            print(f"Loop Error: {e}")
            time.sleep(60)



if __name__ == "__main__":
    main()

