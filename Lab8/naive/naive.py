# naive/naive_app.py
from datetime import datetime, timedelta


class NaiveCinema:
    def __init__(self):
        self.sessions = {
            "s1": {"movie": "Дюна", "base_price": 400.0, "rows": 5, "seats": 8,
                   "start": datetime.now() + timedelta(days=1), "taken": set()},
        }
        self.tickets = {}
        self.next_id = 1

    def price(self, session_id, ticket_type, tariff):
        base = self.sessions[session_id]["base_price"]
        if tariff == "weekday":
            if ticket_type == "regular":
                k = 1.0
            elif ticket_type == "vip":
                k = 1.6
            elif ticket_type == "student":
                k = 0.7
            else:
                raise ValueError("unknown ticket type")
        elif tariff == "weekend":
            if ticket_type == "regular":
                k = 1.3
            elif ticket_type == "vip":
                k = 2.21
            elif ticket_type == "student":
                k = 1.105
            else:
                raise ValueError("unknown ticket type")
        elif tariff == "special":
            if ticket_type == "regular":
                k = 0.6
            elif ticket_type == "vip":
                k = 0.72
            elif ticket_type == "student":
                k = 0.54
            else:
                raise ValueError("unknown ticket type")
        else:
            raise ValueError("unknown tariff")
        return round(base * k, 2)

    def create_ticket(self, session_id, ticket_type, row, seat, customer, tariff, card=None):
        price = self.price(session_id, ticket_type, tariff)
        ticket = {
            "id": "t%d" % self.next_id, "session_id": session_id, "type": ticket_type,
            "row": row, "seat": seat, "customer": customer,
            "price": price, "status": "sold",
        }
        if ticket_type == "vip":
            ticket["lounge"] = True
        elif ticket_type == "student":
            ticket["card"] = card
        self.next_id += 1
        return ticket

    def handle(self, command, **kw):
        if command == "sell":
            session = self.sessions[kw["session_id"]]
            place = (kw["row"], kw["seat"])
            if place in session["taken"]:
                print("Место занято")
                return None
            if "tariff" not in kw:
                kw["tariff"] = "weekday"
            ticket = self.create_ticket(**kw)
            self.tickets[ticket["id"]] = ticket
            session["taken"].add(place)
            print("Продан билет", ticket["id"], ticket["price"])
            return ticket
        elif command == "return":
            ticket = self.tickets[kw["ticket_id"]]
            ticket["status"] = "returned"
            session = self.sessions[ticket["session_id"]]
            session["taken"].discard((ticket["row"], ticket["seat"]))
            refund = ticket["price"] * (0.5 if ticket["type"] == "vip" else 1.0)
            print("Возврат", round(refund, 2))
            return refund
        else:
            raise ValueError("unknown command")


if __name__ == "__main__":
    cinema = NaiveCinema()
    cinema.handle("sell", session_id="s1", ticket_type="regular", row=1, seat=1,
                  customer="Иванов", tariff="weekday")
    cinema.handle("sell", session_id="s1", ticket_type="vip", row=2, seat=3,
                  customer="Петров", tariff="weekend")
    cinema.handle("sell", session_id="s1", ticket_type="student", row=3, seat=4,
                  customer="Сидоров", tariff="weekday")
    cinema.handle("sell", session_id="s1", ticket_type="regular", row=1, seat=1,
                  customer="Кузнецов")
    cinema.handle("return", ticket_id="t2")
    print("Билетов:", len(cinema.tickets))