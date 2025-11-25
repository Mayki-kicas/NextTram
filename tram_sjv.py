#!/usr/bin/env python3
"""
CLI tool to display upcoming tram arrivals at Saint-Jean-de-Védas Centre.
Fetches real-time GTFS data from Montpellier's transportation network.
"""

import csv
import io
import sys
import zipfile
from datetime import datetime
from typing import Dict, List

import requests
from google.transit import gtfs_realtime_pb2

# Suppress SSL warnings for production
import warnings
warnings.filterwarnings('ignore', message='Unverified HTTPS request')

# GTFS data endpoints
GTFS_RT_TRIP_UPDATES = "https://data.montpellier3m.fr/TAM_MMM_GTFSRT/TripUpdate.pb"
GTFS_STATIC = "https://data.montpellier3m.fr/TAM_MMM_GTFSRT/GTFS.zip"

# Target destination filter
TARGET_DESTINATION = "SABLASSOU"

def get_stop_id_for_sjv_centre() -> List[Dict]:
    """
    Retrieve stop information for Saint-Jean de Védas Centre from static GTFS.

    Returns:
        List of dictionaries containing stop information
    """
    print("📥 Downloading GTFS data...")
    try:
        response = requests.get(GTFS_STATIC, timeout=10)
        response.raise_for_status()

        stops = []
        with zipfile.ZipFile(io.BytesIO(response.content)) as gtfs_zip:
            with gtfs_zip.open('stops.txt') as stops_file:
                reader = csv.DictReader(io.TextIOWrapper(stops_file, 'utf-8'))
                for row in reader:
                    if 'saint-jean de védas centre' in row['stop_name'].lower():
                        stops.append(row)

        return stops

    except Exception as e:
        print(f"❌ Error downloading GTFS data: {e}")
        sys.exit(1)

def get_route_info() -> tuple[Dict, Dict]:
    """
    Fetch route and trip information from static GTFS data.

    Returns:
        Tuple containing routes dictionary and trips dictionary
    """
    try:
        response = requests.get(GTFS_STATIC, timeout=10)
        response.raise_for_status()
        routes = {}

        with zipfile.ZipFile(io.BytesIO(response.content)) as gtfs_zip:
            # Load route information
            with gtfs_zip.open('routes.txt') as routes_file:
                reader = csv.DictReader(io.TextIOWrapper(routes_file, 'utf-8'))
                for row in reader:
                    routes[row['route_id']] = row

            # Load trip information for headsigns and directions
            trips = {}
            with gtfs_zip.open('trips.txt') as trips_file:
                reader = csv.DictReader(io.TextIOWrapper(trips_file, 'utf-8'))
                for row in reader:
                    trips[row['trip_id']] = {
                        'headsign': row.get('trip_headsign', 'N/A'),
                        'direction_id': row.get('direction_id', 'N/A')
                    }

        return routes, trips

    except Exception as e:
        print(f"❌ Error loading route information: {e}")
        sys.exit(1)

def get_next_trams(stop_ids: List[str]) -> List[Dict]:
    """
    Fetch upcoming tram arrivals for specified stop IDs.

    Args:
        stop_ids: List of stop IDs to query

    Returns:
        List of dictionaries containing tram arrival information
    """
    print("\n🚊 Searching for upcoming departures...")

    try:
        # Download route and trip information
        routes, trips = get_route_info()

        # Download real-time data
        response = requests.get(GTFS_RT_TRIP_UPDATES, timeout=10)
        response.raise_for_status()

        # Parse GTFS-RT protobuf
        feed = gtfs_realtime_pb2.FeedMessage()
        feed.ParseFromString(response.content)

        # Extract arrival times for specified stops
        next_trams = []
        current_time = datetime.now()

        for entity in feed.entity:
            if not entity.HasField('trip_update'):
                continue

            trip_id = entity.trip_update.trip.trip_id if entity.trip_update.trip.trip_id else None

            for stop_time_update in entity.trip_update.stop_time_update:
                if stop_time_update.stop_id not in stop_ids:
                    continue

                if not stop_time_update.HasField('arrival'):
                    continue

                arrival_time = datetime.fromtimestamp(stop_time_update.arrival.time)
                time_diff = (arrival_time - current_time).total_seconds() / 60

                if time_diff <= 0:
                    continue

                # Retrieve destination
                destination = 'N/A'
                if trip_id and trip_id in trips:
                    destination = trips[trip_id]['headsign']

                next_trams.append({
                    'arrival': arrival_time,
                    'minutes': int(time_diff),
                    'route': entity.trip_update.trip.route_id if entity.trip_update.trip.route_id else 'N/A',
                    'destination': destination,
                    'trip_id': trip_id,
                    'stop_id': stop_time_update.stop_id
                })

        # Sort by arrival time
        next_trams.sort(key=lambda x: x['arrival'])

        # Deduplicate identical entries
        seen = set()
        unique_trams = []
        for tram in next_trams:
            key = (tram['arrival'].strftime('%H:%M'), tram['route'], tram['destination'])
            if key not in seen:
                seen.add(key)
                unique_trams.append(tram)

        return unique_trams

    except Exception as e:
        print(f"❌ Error fetching tram data: {e}")
        sys.exit(1)

def main():
    """Main entry point for the CLI tool."""
    print("🚊 NextTram - Saint-Jean-de-Védas Centre\n")
    print("=" * 60)

    # Find Saint-Jean de Védas Centre stops
    stops = get_stop_id_for_sjv_centre()

    if not stops:
        print("❌ Stop 'Saint-Jean de Védas Centre' not found")
        sys.exit(1)

    # Display found stops
    print(f"📍 Found {len(stops)} stop(s):")
    for stop in stops:
        print(f"   - {stop['stop_name']} (ID: {stop['stop_id']})")

    # Extract stop IDs
    stop_ids = [stop['stop_id'] for stop in stops]

    # Fetch upcoming trams for all stops
    next_trams = get_next_trams(stop_ids)

    if not next_trams:
        print("\n❌ No upcoming trams scheduled")
        sys.exit(0)

    # Filter for trams heading to Notre-Dame de Sablassou
    filtered_trams = [t for t in next_trams if TARGET_DESTINATION in t['destination'].upper()]

    if not filtered_trams:
        print(f"\n❌ No trams to Notre-Dame de Sablassou scheduled")
        sys.exit(0)

    print(f"\n⏰ Upcoming departures to Montpellier ({datetime.now().strftime('%H:%M:%S')}):")
    print(f"🎯 Direction: Notre-Dame de Sablassou")
    print("=" * 70)

    # Display next 10 trams
    for index, tram in enumerate(filtered_trams[:10], 1):
        if tram['minutes'] < 1:
            time_str = "⚠️  Approaching"
        elif tram['minutes'] == 1:
            time_str = "🔥 1 minute"
        else:
            time_str = f"⏱️  {tram['minutes']} min"

        print(f"  {index:2d}. {time_str:20s} {tram['arrival'].strftime('%H:%M')}")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n👋 Goodbye!")
        sys.exit(0)
    except Exception as e:
        print(f"\n❌ Unexpected error: {e}")
        sys.exit(1)
