import csv
import json
from typing import List, Dict, Tuple
import heapq

class Station:
    def __init__(self, station_id, name, lines):
        self.station_id = station_id
        self.name = name
        self.lines = lines
        self.connections = {}  # {neighbor_station_id: distance}
    
    def add_connection(self, neighbor_id, distance):
        self.connections[neighbor_id] = distance
    
    def __str__(self):
        return f"{self.name} (Lines: {', '.join(self.lines)})"

class MetroLine:
    def __init__(self, name, color):
        self.name = name
        self.color = color

class Ticket:
    def __init__(self, ticket_id, user_id, origin, destination, price, path, instructions):
        self.ticket_id = ticket_id
        self.user_id = user_id
        self.origin = origin
        self.destination = destination
        self.price = price
        self.path = path
        self.instructions = instructions
        
    
    def display_ticket(self):
        print(f"\n=== TICKET #{self.ticket_id} ===")
        print(f"From: {self.origin.name}")
        print(f"To: {self.destination.name}")
        print(f"Price: ${self.price:.2f}")
        print("\nRoute Instructions:")
        for i, instruction in enumerate(self.instructions, 1):
            print(f"{i}. {instruction}")
        print("=" * 30)

class User:
    def __init__(self, user_id, name):
        self.user_id = user_id
        self.name = name
        self.tickets = []
    
    def add_ticket(self, ticket):
        self.tickets.append(ticket)
    
    def view_tickets(self):
        if not self.tickets:
            print("No tickets purchased yet.")
            return
        
        print(f"\n=== TICKETS FOR {self.name} ===")
        for ticket in self.tickets:
            ticket.display_ticket()

class MetroSystem:
    def __init__(self):
        self.stations = {}
        self.lines = {}
        self.users = {}
        self.tickets = {}
        self.next_ticket_id = 1
        self.next_user_id = 1
    
    def load_data(self):
        # Load metro lines
        try:
            with open('lines.csv', 'r') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    self.lines[row['name']] = MetroLine(row['name'], row['color'])
        except FileNotFoundError:
            print("Lines file not found. Starting with empty system.")
        
        # Load stations
        try:
            with open('stations.csv', 'r') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    lines = [line.strip() for line in row['line'].split(',')]
                    station = Station(int(row['id']), row['name'], lines)
                    self.stations[int(row['id'])] = station
        except FileNotFoundError:
            print("Stations file not found. Starting with empty system.")
        
        # Load connections
        try:
            with open('connections.csv', 'r') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    station1_id = int(row['station1_id'])
                    station2_id = int(row['station2_id'])
                    distance = int(row['distance'])
                    
                    if station1_id in self.stations:
                        self.stations[station1_id].add_connection(station2_id, distance)
                    if station2_id in self.stations:
                        self.stations[station2_id].add_connection(station1_id, distance)
        except FileNotFoundError:
            print("Connections file not found. Starting with empty system.")
        
        # Load users
        try:
            with open('users.csv', 'r') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    user = User(int(row['user_id']), row['name'])
                    self.users[int(row['user_id'])] = user
                    self.next_user_id = max(self.next_user_id, int(row['user_id']) + 1)
        except FileNotFoundError:
            print("Users file not found. Starting with empty user database.")
        
        # Load tickets
        try:
            with open('tickets.csv', 'r') as file:
                reader = csv.DictReader(file)
                for row in reader:
                    origin = self.stations.get(int(row['origin']))
                    destination = self.stations.get(int(row['destination']))
                    if origin and destination:
                        ticket = Ticket(
                            int(row['ticket_id']),
                            int(row['user_id']),
                            origin,
                            destination,
                            float(row['price']),
                            json.loads(row['path']),
                            json.loads(row['instructions'])
                        )
                        self.tickets[int(row['ticket_id'])] = ticket
                        self.next_ticket_id = max(self.next_ticket_id, int(row['ticket_id']) + 1)
                        
                        # Add ticket to user
                        if int(row['user_id']) in self.users:
                            self.users[int(row['user_id'])].add_ticket(ticket)
        except FileNotFoundError:
            print("Tickets file not found. Starting with empty ticket database.")
    
    def save_data(self):
        # Save users
        with open('users.csv', 'w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(['user_id', 'name'])
            for user in self.users.values():
                writer.writerow([user.user_id, user.name])
        
        # Save tickets
        with open('tickets.csv', 'w', newline='') as file:
            writer = csv.writer(file)
            writer.writerow(['ticket_id', 'user_id', 'origin', 'destination', 'price', 'path', 'instructions'])
            for ticket in self.tickets.values():
                writer.writerow([
                    ticket.ticket_id,
                    ticket.user_id,
                    ticket.origin.station_id,
                    ticket.destination.station_id,
                    ticket.price,
                    json.dumps(ticket.path),
                    json.dumps(ticket.instructions),
                    
                ])
    
    def find_shortest_path(self, start_id, end_id): 
        """Find shortest path using Dijkstra's algorithm and generate instructions"""
        distances = {station_id: float('inf') for station_id in self.stations}
        previous = {station_id: None for station_id in self.stations}
        distances[start_id] = 0
        
        pq = [(0, start_id)]
        
        while pq:
            current_distance, current_id = heapq.heappop(pq)
            
            if current_distance > distances[current_id]:
                continue
            
            if current_id == end_id:
                break
            
            for neighbor_id, distance in self.stations[current_id].connections.items():
                new_distance = current_distance + distance
                if new_distance < distances[neighbor_id]:
                    distances[neighbor_id] = new_distance
                    previous[neighbor_id] = current_id
                    heapq.heappush(pq, (new_distance, neighbor_id))
        
        # Reconstruct path
        path = []
        current = end_id
        while current is not None:
            path.append(current)
            current = previous[current]
        path.reverse()
        
        # Generate instructions
        instructions = self._generate_instructions(path)
        
        return path, distances[end_id], instructions
    
    def _generate_instructions(self, path):
        """Generate step-by-step instructions for the journey"""
        instructions = []
        
        if len(path) < 2:
            return instructions
        
        # Start instruction
        start_station = self.stations[path[0]]
        instructions.append(f"Start at {start_station.name}")
        
        current_line = start_station.lines[0]
        
        for i in range(1, len(path)):
            current_station = self.stations[path[i]]
            prev_station = self.stations[path[i-1]]
            
            # Check for line change
            common_lines = set(prev_station.lines) & set(current_station.lines)
            
            if not common_lines:
                # Line change needed
                possible_lines = set(prev_station.lines) & set(self.stations[path[i]].lines)
                if possible_lines:
                    new_line = list(possible_lines)[0]
                    instructions.append(f"Change from {current_line} line to {new_line} line at {prev_station.name}")
                    current_line = new_line
                else:
                    instructions.append(f"Transfer at {prev_station.name} (complex transfer)")
            else:
                # Continue on same line
                if i == 1:  # First move after start
                    instructions.append(f"Take {current_line} line towards {current_station.name}")
                elif i == len(path) - 1:  # Last station
                    instructions.append(f"Arrive at {current_station.name}")
        
        return instructions
    
    def calculate_price(self, distance: float) -> float:
        """Calculate ticket price based on distance"""
        base_fare = 2.00
        per_station_rate = 0.50
        return base_fare + (distance * per_station_rate)
    
    def list_stations(self):
        print("\n=== METRO STATIONS ===")
        for station in sorted(self.stations.values(), key=lambda x: x.name):
            print(f"{station.station_id}. {station}")
    
    def purchase_ticket(self, user_id: int, origin_id: int, destination_id: int) -> Ticket:
        if origin_id not in self.stations or destination_id not in self.stations:
            raise ValueError("Invalid station ID")
        
        if origin_id == destination_id:
            raise ValueError("Origin and destination cannot be the same")
        
        path, distance, instructions = self.find_shortest_path(origin_id, destination_id)
        price = self.calculate_price(distance)
        
        ticket = Ticket(
            self.next_ticket_id,
            user_id,
            self.stations[origin_id],
            self.stations[destination_id],
            price,
            path,
            instructions
        )
        
        self.tickets[self.next_ticket_id] = ticket
        self.users[user_id].add_ticket(ticket)
        self.next_ticket_id += 1
        
        return ticket
    
    def create_user(self, name: str) -> User:
        user = User(self.next_user_id, name)
        self.users[self.next_user_id] = user
        self.next_user_id += 1
        return user

def main():
    metro = MetroSystem()
    metro.load_data()
    
    current_user = None
    
    print("=== METRO TICKET PURCHASING SYSTEM ===")
    
    while True:
        print("\nMain Menu:")
        print("1. List all stations")
        print("2. Create new user")
        print("3. Select user")
        print("4. Purchase ticket")
        print("5. View my tickets")
        print("6. Exit")
        
        choice = input("Enter your choice (1-6): ").strip()
        
        if choice == '1':
            metro.list_stations()
        
        elif choice == '2':
            name = input("Enter your name: ").strip()
            if name:
                user = metro.create_user(name)
                current_user = user
                print(f"User created successfully! Your user ID is: {user.user_id}")
            else:
                print("Name cannot be empty.")
        
        elif choice == '3':
            try:
                user_id = int(input("Enter your user ID: "))
                if user_id in metro.users:
                    current_user = metro.users[user_id]
                    print(f"Welcome back, {current_user.name}!")
                else:
                    print("User not found.")
            except ValueError:
                print("Please enter a valid user ID.")
        
        elif choice == '4':
            if not current_user:
                print("Please create or select a user first.")
                continue
            
            try:
                metro.list_stations()
                origin_id = int(input("Enter origin station ID: "))
                destination_id = int(input("Enter destination station ID: "))
                
                ticket = metro.purchase_ticket(current_user.user_id, origin_id, destination_id)
                print("\nTicket purchased successfully!")
                ticket.display_ticket()
                
            except ValueError as e:
                print(f"Error: {e}")
            except Exception as e:
                print(f"An error occurred: {e}")
        
        elif choice == '5':
            if not current_user:
                print("Please create or select a user first.")
                continue
            current_user.view_tickets()
        
        elif choice == '6':
            metro.save_data()
            print("Thank you for using the Metro Ticket System!")
            break
        
        else:
            print("Invalid choice. Please try again.")

if __name__ == "__main__":
    main()