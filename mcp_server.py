
import sqlite3
from mcp.server.mcpserver import MCPServer

mcp = MCPServer("PrepPilot")

DB = "preppilot.db"


@mcp.tool()
def create_order(
    customer: str,
    item: str,
    quantity: int,
    due_date: str = "",
    notes: str = ""
) -> str:
    """Create a new customer order in PrepPilot."""

    if not customer.strip() or not item.strip() or quantity < 1:
        return "Invalid order details."

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO orders
        (customer, item, quantity, due_date, notes, status)
        VALUES (?, ?, ?, ?, ?, 'Pending')
    """, (customer, item, quantity, due_date, notes))

    order_id = cursor.lastrowid
    conn.commit()
    conn.close()

    return f"Order #{order_id} created successfully for {customer}."


@mcp.tool()
def list_orders() -> str:
    """Show all orders saved in PrepPilot."""

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, customer, item, quantity, due_date, status
        FROM orders ORDER BY id DESC
    """)

    orders = cursor.fetchall()
    conn.close()

    if not orders:
        return "No orders found."

    return "\n".join(
        f"Order {o[0]}: {o[1]}, {o[2]}, Quantity: {o[3]}, "
        f"Due: {o[4]}, Status: {o[5]}"
        for o in orders
    )


@mcp.tool()
def update_order_status(order_id: int, status: str) -> str:
    """Update an order status in PrepPilot."""

    if status not in ["Pending", "Preparing", "Completed"]:
        return "Invalid status."

    conn = sqlite3.connect(DB)
    cursor = conn.cursor()

    cursor.execute(
        "UPDATE orders SET status=? WHERE id=?",
        (status, order_id)
    )

    updated = cursor.rowcount
    conn.commit()
    conn.close()

    if updated:
        return f"Order {order_id} updated to {status}."

    return "Order not found."


if __name__ == "__main__":
    mcp.run(
        transport="streamable-http",
        host="127.0.0.1",
        port=8001,
        stateless_http=True,
        json_response=True
    )
