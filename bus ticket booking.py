"""
Bus Ticket Booking Management System
Run: python main.py
Uses only Python's standard library.
"""
import json
import re
import uuid
import random
import logging
from abc import ABC, abstractmethod
from datetime import datetime
from pathlib import Path
from statistics import mean

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
BUS_FILE = DATA_DIR / "buses.json"
BOOKING_FILE = DATA_DIR / "bookings.json"
LOG_FILE = DATA_DIR / "booking.log"

DATA_DIR.mkdir(exist_ok=True)
logging.basicConfig(filename=LOG_FILE, level=logging.INFO,
                    format="%(asctime)s - %(levelname)s - %(message)s")


def load_json(path, default):
    """Read JSON data; return a default value if the file is missing or invalid."""
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return default
    except json.JSONDecodeError:
        print(f"Warning: {path.name} is damaged. Starting with default data.")
        return default


def save_json(path, data):
    """Write data to a JSON file."""
    with path.open("w", encoding="utf-8") as file:
        json.dump(data, file, indent=4)


def seed_buses():
    """Create sample buses the first time the application runs."""
    if BUS_FILE.exists():
        return
    buses = [
        {"bus_id": "B101", "operator": "City Express", "source": "Hyderabad",
         "destination": "Vijayawada", "departure": "08:00", "price": 650,
         "seats": 4, "type": "AC"},
        {"bus_id": "B102", "operator": "Green Travels", "source": "Hyderabad",
         "destination": "Vijayawada", "departure": "21:30", "price": 800,
         "seats": 3, "type": "Sleeper"},
        {"bus_id": "B103", "operator": "South Star", "source": "Hyderabad",
         "destination": "Chennai", "departure": "19:00", "price": 1100,
         "seats": 5, "type": "AC"},
        {"bus_id": "B104", "operator": "Metro Lines", "source": "Vijayawada",
         "destination": "Hyderabad", "departure": "06:30", "price": 600,
         "seats": 6, "type": "Non-AC"}
    ]
    save_json(BUS_FILE, buses)


class Payment(ABC):
    """Abstraction: every payment type must implement pay()."""
    @abstractmethod
    def pay(self, amount):
        pass


class UpiPayment(Payment):
    def pay(self, amount):
        print(f"UPI payment of Rs. {amount:.2f} successful (demo).")
        return True


class CashPayment(Payment):
    def pay(self, amount):
        print(f"Cash payment of Rs. {amount:.2f} selected (demo).")
        return True


class Bus:
    """Bus class: constructor, attributes and encapsulated seat count."""
    def __init__(self, details):
        self.bus_id = details["bus_id"]
        self.operator = details["operator"]
        self.source = details["source"]
        self.destination = details["destination"]
        self.departure = details["departure"]
        self.price = float(details["price"])
        self.bus_type = details["type"]
        self.__available_seats = int(details["seats"])

    @property
    def available_seats(self):
        return self.__available_seats

    def reserve_seats(self, count):
        if count <= 0 or count > self.__available_seats:
            raise ValueError("Requested number of seats is not available.")
        self.__available_seats -= count

    def release_seats(self, count):
        self.__available_seats += count

    def fare(self, count):
        # Operators and formatting
        service_fee = self.price * 0.05
        return (self.price + service_fee) * count


class Booking:
    def __init__(self, bus_id, passenger, phone, email, seats, amount):
        self.booking_id = str(uuid.uuid4())[:8].upper()
        self.bus_id = bus_id
        self.passenger = passenger
        self.phone = phone
        self.email = email
        self.seats = seats
        self.amount = round(amount, 2)
        self.booked_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        self.status = "CONFIRMED"

    def to_dict(self):
        return self.__dict__.copy()


class BusBookingSystem:
    def __init__(self):
        seed_buses()
        self.bus_records = load_json(BUS_FILE, [])
        self.bookings = load_json(BOOKING_FILE, [])

    def save(self):
        save_json(BUS_FILE, self.bus_records)
        save_json(BOOKING_FILE, self.bookings)

    def get_bus(self, bus_id):
        for item in self.bus_records:
            if item["bus_id"].lower() == bus_id.lower():
                return item
        return None

    def search_buses(self, source, destination):
        # Case-insensitive string comparison and list comprehension
        matches = [
            Bus(item) for item in self.bus_records
            if item["source"].casefold() == source.strip().casefold()
            and item["destination"].casefold() == destination.strip().casefold()
        ]
        return matches

    def display_buses(self, buses):
        if not buses:
            print("\nNo buses found for this route.")
            return
        print("\nAVAILABLE BUSES")
        print("-" * 83)
        print(f"{'ID':<8}{'Operator':<18}{'Type':<12}{'Departure':<13}{'Fare':<12}{'Seats'}")
        print("-" * 83)
        for bus in buses:
            print(f"{bus.bus_id:<8}{bus.operator:<18}{bus.bus_type:<12}"
                  f"{bus.departure:<13}Rs.{bus.price:<9.2f}{bus.available_seats}")
        print("-" * 83)

    @staticmethod
    def validate_passenger(name, phone, email):
        if not name.strip():
            raise ValueError("Passenger name cannot be empty.")
        if not re.fullmatch(r"[6-9]\d{9}", phone):
            raise ValueError("Enter a valid 10-digit Indian mobile number.")
        if not re.fullmatch(r"[\w.+-]+@[\w-]+\.[A-Za-z]{2,}", email):
            raise ValueError("Enter a valid email address.")

    def book_ticket(self, bus_id, name, phone, email, seat_count, payment):
        self.validate_passenger(name, phone, email)
        record = self.get_bus(bus_id)
        if record is None:
            raise ValueError("Bus ID not found.")

        bus = Bus(record)
        bus.reserve_seats(seat_count)
        amount = bus.fare(seat_count)

        # Polymorphism: the same pay() call works for different payment objects.
        if not payment.pay(amount):
            bus.release_seats(seat_count)
            raise ValueError("Payment failed.")

        record["seats"] = bus.available_seats
        booking = Booking(bus_id, name.strip(), phone, email.strip(),
                          seat_count, amount)
        self.bookings.append(booking.to_dict())
        self.save()
        logging.info("Booking %s created for bus %s", booking.booking_id, bus_id)
        return booking

    def cancel_ticket(self, booking_id):
        for booking in self.bookings:
            if booking["booking_id"].casefold() == booking_id.casefold():
                if booking["status"] == "CANCELLED":
                    raise ValueError("This ticket is already cancelled.")
                booking["status"] = "CANCELLED"
                record = self.get_bus(booking["bus_id"])
                if record:
                    record["seats"] += booking["seats"]
                self.save()
                logging.info("Booking %s cancelled", booking_id)
                return booking
        raise ValueError("Booking ID not found.")

    def show_booking(self, booking_id):
        for booking in self.bookings:
            if booking["booking_id"].casefold() == booking_id.casefold():
                for key, value in booking.items():
                    print(f"{key.replace('_', ' ').title():<18}: {value}")
                return
        print("Booking not found.")

    def report(self):
        confirmed = [b for b in self.bookings if b["status"] == "CONFIRMED"]
        total_revenue = sum(b["amount"] for b in confirmed)
        print("\nBOOKING REPORT")
        print(f"Total bookings: {len(self.bookings)}")
        print(f"Confirmed bookings: {len(confirmed)}")
        print(f"Cancelled bookings: {len(self.bookings) - len(confirmed)}")
        print(f"Confirmed revenue: Rs. {total_revenue:.2f}")
        if confirmed:
            print(f"Average confirmed ticket value: Rs. {mean(b['amount'] for b in confirmed):.2f}")

    def assistant(self):
        """Simple rule-based virtual assistant."""
        print("\nAssistant: Ask about search, booking, cancellation or help.")
        question = input("You: ").strip().lower()
        if "search" in question:
            print("Assistant: Choose option 1 to search buses.")
        elif "cancel" in question:
            print("Assistant: Choose option 3 and enter your booking ID.")
        elif "book" in question:
            print("Assistant: Search for a bus first, then choose option 2.")
        else:
            print("Assistant: Available commands are search, book, cancel and help.")

    def run(self):
        while True:
            print("\n========== BUS TICKET BOOKING SYSTEM ==========")
            print("1. Search buses")
            print("2. Book ticket")
            print("3. Cancel ticket")
            print("4. View booking")
            print("5. Booking report")
            print("6. Virtual assistant")
            print("7. Exit")
            choice = input("Enter your choice: ").strip()

            try:
                if choice == "1":
                    source = input("From: ")
                    destination = input("To: ")
                    self.display_buses(self.search_buses(source, destination))

                elif choice == "2":
                    source = input("From: ")
                    destination = input("To: ")
                    buses = self.search_buses(source, destination)
                    self.display_buses(buses)
                    if not buses:
                        continue
                    bus_id = input("Enter Bus ID: ").strip()
                    name = input("Passenger name: ")
                    phone = input("Mobile number: ").strip()
                    email = input("Email: ").strip()
                    seats = int(input("Number of seats: "))
                    pay_choice = input("Payment (1=UPI, 2=Cash): ").strip()
                    payment = UpiPayment() if pay_choice == "1" else CashPayment()
                    booking = self.book_ticket(bus_id, name, phone, email, seats, payment)
                    print("\nTICKET BOOKED SUCCESSFULLY!")
                    print(f"Booking ID: {booking.booking_id}")
                    print(f"Total amount: Rs. {booking.amount:.2f}")

                elif choice == "3":
                    booking_id = input("Enter booking ID: ").strip()
                    booking = self.cancel_ticket(booking_id)
                    print(f"Booking {booking['booking_id']} cancelled successfully.")

                elif choice == "4":
                    self.show_booking(input("Enter booking ID: ").strip())

                elif choice == "5":
                    self.report()

                elif choice == "6":
                    self.assistant()

                elif choice == "7":
                    print("Thank you for using the Bus Booking System!")
                    break

                else:
                    print("Invalid choice. Select a number from 1 to 7.")

            except ValueError as error:
                print(f"Input error: {error}")
            except (KeyError, TypeError) as error:
                print(f"Data error: {error}")
            except Exception as error:
                logging.exception("Unexpected application error")
                print(f"Unexpected error: {error}")


if __name__ == "__main__":
    BusBookingSystem().run()
