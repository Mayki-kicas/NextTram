#!/usr/bin/env python3
"""
Flask web server for displaying tram schedules from Montpellier's GTFS data.
Provides real-time tram arrival information for Saint-Jean-de-Védas Centre station.
"""

import csv
import io
import logging
import zipfile
from datetime import datetime
from typing import Dict, List, Optional, Tuple

import requests
from flask import Flask, jsonify, render_template
from google.transit import gtfs_realtime_pb2

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Suppress SSL warnings for production
import warnings
warnings.filterwarnings('ignore', message='Unverified HTTPS request')

app = Flask(__name__)

# GTFS data endpoints
GTFS_RT_TRIP_UPDATES = "https://data.montpellier3m.fr/TAM_MMM_GTFSRT/TripUpdate.pb"
GTFS_STATIC = "https://data.montpellier3m.fr/TAM_MMM_GTFSRT/GTFS.zip"

# Global cache for static GTFS data
_routes_cache: Optional[Dict] = None
_trips_cache: Optional[Dict] = None

def get_route_info() -> Tuple[Dict, Dict]:
    """
    Fetch and cache route and trip information from static GTFS data.

    Returns:
        Tuple containing routes dictionary and trips dictionary
    """
    global _routes_cache, _trips_cache

    if _routes_cache is not None and _trips_cache is not None:
        return _routes_cache, _trips_cache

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

        _routes_cache = routes
        _trips_cache = trips
        logger.info(f"Loaded {len(routes)} routes and {len(trips)} trips from GTFS")
        return routes, trips

    except Exception as e:
        logger.error(f"Error loading route info: {e}")
        raise

def get_stop_ids() -> List[str]:
    """
    Retrieve stop IDs for Saint-Jean de Védas Centre station.

    Returns:
        List of stop IDs matching the station name
    """
    try:
        response = requests.get(GTFS_STATIC, timeout=10)
        response.raise_for_status()
        stops = []

        with zipfile.ZipFile(io.BytesIO(response.content)) as gtfs_zip:
            with gtfs_zip.open('stops.txt') as stops_file:
                reader = csv.DictReader(io.TextIOWrapper(stops_file, 'utf-8'))
                for row in reader:
                    if 'saint-jean de védas centre' in row['stop_name'].lower():
                        stops.append(row['stop_id'])

        logger.info(f"Found {len(stops)} stop IDs for Saint-Jean de Védas Centre")
        return stops

    except Exception as e:
        logger.error(f"Error loading stop IDs: {e}")
        raise

def get_next_trams() -> List[Dict]:
    """
    Fetch upcoming tram arrivals from real-time GTFS data.

    Returns:
        List of dictionaries containing tram arrival information
    """
    try:
        routes, trips = get_route_info()
        stop_ids = get_stop_ids()

        response = requests.get(GTFS_RT_TRIP_UPDATES, timeout=10)
        response.raise_for_status()

        feed = gtfs_realtime_pb2.FeedMessage()
        feed.ParseFromString(response.content)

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

                destination = 'N/A'
                if trip_id and trip_id in trips:
                    destination = trips[trip_id]['headsign']

                # Filter for Notre-Dame de Sablassou direction only
                if 'SABLASSOU' not in destination.upper():
                    continue

                next_trams.append({
                    'arrival': arrival_time.strftime('%H:%M'),
                    'minutes': int(time_diff),
                    'route': entity.trip_update.trip.route_id if entity.trip_update.trip.route_id else 'N/A',
                    'destination': destination
                })

        # Sort by arrival time
        next_trams.sort(key=lambda x: x['minutes'])

        # Deduplicate entries with same arrival time and destination
        seen = set()
        unique_trams = []
        for tram in next_trams:
            key = (tram['arrival'], tram['destination'])
            if key not in seen:
                seen.add(key)
                unique_trams.append(tram)

        logger.info(f"Found {len(unique_trams)} upcoming trams")
        return unique_trams[:10]

    except Exception as e:
        logger.error(f"Error fetching tram data: {e}")
        raise

@app.route('/')
def index():
    """Render the main dashboard page."""
    return render_template('index.html')


@app.route('/api/trams')
def api_trams():
    """
    API endpoint to retrieve upcoming tram schedules.

    Returns:
        JSON response with tram data or error message
    """
    try:
        trams = get_next_trams()
        return jsonify({
            'success': True,
            'trams': trams,
            'updated_at': datetime.now().strftime('%H:%M:%S')
        })
    except Exception as e:
        logger.error(f"API error: {e}")
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


if __name__ == '__main__':
    logger.info("Starting NextTram server on port 5001")
    app.run(host='0.0.0.0', port=5001, debug=False)
