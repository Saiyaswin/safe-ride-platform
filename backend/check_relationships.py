
from sqlalchemy import text
from app.database import engine


def run_check(conn, label, query):
    result = conn.execute(text(query)).scalar()
    passed = result == 0

    print(
        f"{'PASS' if passed else 'REVIEW'} | "
        f"{label}: {result}"
    )

    return passed


def run_count(conn, label, query):
    result = conn.execute(text(query)).scalar()
    print(f"{label}: {result}")


def main():
    passed_checks = 0
    failed_checks = 0

    checks = {
        "Partners without users": """
            SELECT COUNT(*) FROM partners p
            LEFT JOIN users u ON p.user_id = u.user_id
            WHERE u.user_id IS NULL
        """,

        "Duplicate partner user links": """
            SELECT COUNT(*) FROM (
                SELECT user_id FROM partners
                GROUP BY user_id HAVING COUNT(*) > 1
            ) x
        """,

        "Vehicles without partners": """
            SELECT COUNT(*) FROM vehicles v
            LEFT JOIN partners p ON v.partner_id = p.partner_id
            WHERE p.partner_id IS NULL
        """,

        "Duplicate vehicle registration numbers": """
            SELECT COUNT(*) FROM (
                SELECT vehicle_rto_number FROM vehicles
                WHERE vehicle_rto_number IS NOT NULL
                GROUP BY vehicle_rto_number
                HAVING COUNT(*) > 1
            ) x
        """,

        "Bookings without customers": """
            SELECT COUNT(*) FROM bookings b
            LEFT JOIN users u ON b.user_id = u.user_id
            WHERE u.user_id IS NULL
        """,

        "Bookings without services": """
            SELECT COUNT(*) FROM bookings b
            LEFT JOIN services s ON b.service_id = s.service_id
            WHERE s.service_id IS NULL
        """,

        "Bookings with invalid partners": """
            SELECT COUNT(*) FROM bookings b
            LEFT JOIN partners p ON b.partner_id = p.partner_id
            WHERE b.partner_id IS NOT NULL
            AND p.partner_id IS NULL
        """,

        "Bookings with empty status": """
            SELECT COUNT(*) FROM bookings
            WHERE status IS NULL OR TRIM(status) = ''
        """,

        "Booking requests without bookings": """
            SELECT COUNT(*) FROM booking_requests br
            LEFT JOIN bookings b ON br.booking_id = b.booking_id
            WHERE b.booking_id IS NULL
        """,

        "Booking requests without partners": """
            SELECT COUNT(*) FROM booking_requests br
            LEFT JOIN partners p ON br.partner_id = p.partner_id
            WHERE p.partner_id IS NULL
        """,

        "Duplicate booking-partner requests": """
            SELECT COUNT(*) FROM (
                SELECT booking_id, partner_id
                FROM booking_requests
                GROUP BY booking_id, partner_id
                HAVING COUNT(*) > 1
            ) x
        """,

        "Payments without bookings": """
            SELECT COUNT(*) FROM payments py
            LEFT JOIN bookings b ON py.booking_id = b.booking_id
            WHERE b.booking_id IS NULL
        """,

        "Payments with empty status": """
            SELECT COUNT(*) FROM payments
            WHERE payment_status IS NULL
            OR TRIM(payment_status) = ''
        """,

        "Payments with negative amounts": """
            SELECT COUNT(*) FROM payments
            WHERE amount < 0
        """,

        "Ratings without bookings": """
            SELECT COUNT(*) FROM ratings r
            LEFT JOIN bookings b ON r.booking_id = b.booking_id
            WHERE b.booking_id IS NULL
        """,

        "Ratings without customers": """
            SELECT COUNT(*) FROM ratings r
            LEFT JOIN users u ON r.user_id = u.user_id
            WHERE u.user_id IS NULL
        """,

        "Ratings without partners": """
            SELECT COUNT(*) FROM ratings r
            LEFT JOIN partners p ON r.partner_id = p.partner_id
            WHERE p.partner_id IS NULL
        """,

        "Ratings outside 1-5 range": """
            SELECT COUNT(*) FROM ratings
            WHERE rating < 1 OR rating > 5
        """,

        "Food orders without bookings": """
            SELECT COUNT(*) FROM food_orders fo
            LEFT JOIN bookings b ON fo.booking_id = b.booking_id
            WHERE b.booking_id IS NULL
        """,

        "Food orders without restaurants": """
            SELECT COUNT(*) FROM food_orders fo
            LEFT JOIN restaurants r ON fo.restaurant_id = r.restaurant_id
            WHERE r.restaurant_id IS NULL
        """,

        "Food items without food orders": """
            SELECT COUNT(*) FROM food_order_items fi
            LEFT JOIN food_orders fo
            ON fi.food_order_id = fo.food_order_id
            WHERE fo.food_order_id IS NULL
        """,

        "Food items without menu items": """
            SELECT COUNT(*) FROM food_order_items fi
            LEFT JOIN menu_items mi ON fi.menu_item_id = mi.menu_item_id
            WHERE mi.menu_item_id IS NULL
        """,

        "Food items with invalid quantity": """
            SELECT COUNT(*) FROM food_order_items
            WHERE quantity <= 0
        """,

        "Food items with negative unit price": """
            SELECT COUNT(*) FROM food_order_items
            WHERE unit_price < 0
        """,

        "Menu items without restaurants": """
            SELECT COUNT(*) FROM menu_items mi
            LEFT JOIN restaurants r ON mi.restaurant_id = r.restaurant_id
            WHERE r.restaurant_id IS NULL
        """,

        "Menu items with negative prices": """
            SELECT COUNT(*) FROM menu_items
            WHERE price < 0
        """,

        "Parcel details without bookings": """
            SELECT COUNT(*) FROM parcel_details pd
            LEFT JOIN bookings b ON pd.booking_id = b.booking_id
            WHERE b.booking_id IS NULL
        """,

        "Parcels with invalid weight": """
            SELECT COUNT(*) FROM parcel_details
            WHERE weight_kg <= 0
        """,

        "Ride details without bookings": """
            SELECT COUNT(*) FROM ride_details rd
            LEFT JOIN bookings b ON rd.booking_id = b.booking_id
            WHERE b.booking_id IS NULL
        """,

        "Rides with invalid passenger count": """
            SELECT COUNT(*) FROM ride_details
            WHERE passenger_count <= 0
        """,

        "Partner services without partners": """
            SELECT COUNT(*) FROM partner_services ps
            LEFT JOIN partners p ON ps.partner_id = p.partner_id
            WHERE p.partner_id IS NULL
        """,

        "Partner services without services": """
            SELECT COUNT(*) FROM partner_services ps
            LEFT JOIN services s ON ps.service_id = s.service_id
            WHERE s.service_id IS NULL
        """,

        "Customer wallets without users": """
            SELECT COUNT(*) FROM customer_wallets cw
            LEFT JOIN users u ON cw.user_id = u.user_id
            WHERE u.user_id IS NULL
        """,

        "Customer wallet transactions without wallets": """
            SELECT COUNT(*) FROM customer_wallet_transactions cwt
            LEFT JOIN customer_wallets cw ON cwt.wallet_id = cw.wallet_id
            WHERE cw.wallet_id IS NULL
        """,

        "Customer wallet transactions with invalid bookings": """
            SELECT COUNT(*) FROM customer_wallet_transactions cwt
            LEFT JOIN bookings b ON cwt.booking_id = b.booking_id
            WHERE cwt.booking_id IS NOT NULL
            AND b.booking_id IS NULL
        """,

        "Customer wallet transactions with invalid payments": """
            SELECT COUNT(*) FROM customer_wallet_transactions cwt
            LEFT JOIN payments py ON cwt.payment_id = py.payment_id
            WHERE cwt.payment_id IS NOT NULL
            AND py.payment_id IS NULL
        """,

        "Customer wallet transactions with invalid related transactions": """
            SELECT COUNT(*) FROM customer_wallet_transactions cwt
            LEFT JOIN customer_wallet_transactions parent
            ON cwt.related_transaction_id = parent.transaction_id
            WHERE cwt.related_transaction_id IS NOT NULL
            AND parent.transaction_id IS NULL
        """,

        "Partner wallets without partners": """
            SELECT COUNT(*) FROM partner_wallets pw
            LEFT JOIN partners p ON pw.partner_id = p.partner_id
            WHERE p.partner_id IS NULL
        """,

        "Partner wallet transactions without wallets": """
            SELECT COUNT(*) FROM wallet_transactions wt
            LEFT JOIN partner_wallets pw ON wt.wallet_id = pw.wallet_id
            WHERE pw.wallet_id IS NULL
        """,

        "Partner wallet transactions with invalid bookings": """
            SELECT COUNT(*) FROM wallet_transactions wt
            LEFT JOIN bookings b ON wt.booking_id = b.booking_id
            WHERE wt.booking_id IS NOT NULL
            AND b.booking_id IS NULL
        """,

        "Partner wallet transactions with invalid payments": """
            SELECT COUNT(*) FROM wallet_transactions wt
            LEFT JOIN payments py ON wt.payment_id = py.payment_id
            WHERE wt.payment_id IS NOT NULL
            AND py.payment_id IS NULL
        """,

        "Partner wallet transactions with invalid related transactions": """
            SELECT COUNT(*) FROM wallet_transactions wt
            LEFT JOIN wallet_transactions parent
            ON wt.related_transaction_id = parent.transaction_id
            WHERE wt.related_transaction_id IS NOT NULL
            AND parent.transaction_id IS NULL
        """,

        "Notifications without users": """
            SELECT COUNT(*) FROM notifications n
            LEFT JOIN users u ON n.user_id = u.user_id
            WHERE u.user_id IS NULL
        """,

        "Notifications with invalid bookings": """
            SELECT COUNT(*) FROM notifications n
            LEFT JOIN bookings b ON n.booking_id = b.booking_id
            WHERE n.booking_id IS NOT NULL
            AND b.booking_id IS NULL
        """
    }

    with engine.connect() as conn:
        print("\n" + "=" * 65)
        print("       SAFE RIDE - COMPLETE DATABASE CONSISTENCY CHECK")
        print("=" * 65)

        print("\nTABLE RECORD COUNTS")
        print("-" * 65)

        tables = [
            "users", "partners", "vehicles", "services",
            "partner_services", "bookings", "booking_requests",
            "payments", "ratings", "restaurants", "menu_items",
            "food_orders", "food_order_items", "parcel_details",
            "ride_details", "customer_wallets",
            "customer_wallet_transactions", "partner_wallets",
            "wallet_transactions", "notifications"
        ]

        for table in tables:
            run_count(
                conn,
                table,
                f"SELECT COUNT(*) FROM `{table}`"
            )

        print("\nRELATIONSHIP AND DATA VALIDATION")
        print("-" * 65)

        for label, query in checks.items():
            if run_check(conn, label, query):
                passed_checks += 1
            else:
                failed_checks += 1

        print("\nBOOKING STATUS DISTRIBUTION")
        print("-" * 65)

        result = conn.execute(text("""
            SELECT status, COUNT(*) AS total
            FROM bookings
            GROUP BY status
            ORDER BY status
        """))

        for row in result:
            print(f"{row.status}: {row.total}")

        print("\nPAYMENT STATUS DISTRIBUTION")
        print("-" * 65)

        result = conn.execute(text("""
            SELECT payment_status, COUNT(*) AS total
            FROM payments
            GROUP BY payment_status
            ORDER BY payment_status
        """))

        for row in result:
            print(f"{row.payment_status}: {row.total}")

        print("\n" + "=" * 65)
        print("FINAL DATABASE CHECK SUMMARY")
        print("=" * 65)
        print(f"Total validation checks: {len(checks)}")
        print(f"Passed checks: {passed_checks}")
        print(f"Checks requiring review: {failed_checks}")

        if failed_checks == 0:
            print("\nAll validation checks passed!")
        else:
            print("\nSome checks require review. See REVIEW entries above.")

        print("=" * 65)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print("\nDATABASE CHECK ERROR:")
        print(error)
