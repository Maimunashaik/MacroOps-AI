# KPI Framework

All dashboard metrics are derived from the orders, inventory, picking, delivery, and exceptions tables. Demonstration records are synthetic.

| KPI | Definition | Formula | Required fields | Limitations |
|---|---|---|---|---|
| Total Orders | Orders in selected date range | Count(order_id) | order_datetime, order_id | Synthetic or imported data only |
| Completed Orders | Orders marked Delivered | Count where order_status=Delivered | order_status | Status quality depends on source |
| Pending Orders | Orders not completed/cancelled | Count Pending, Preparing, Out for Delivery | order_status | Status semantics must be mapped |
| Delayed Orders | Orders at risk or breached | Count where sla_status in At Risk, Breached | sla_status | Uses application SLA status |
| SLA Breach Rate | Breached share of all orders | Breached / Total * 100 | sla_status | No timezone conversion currently |
| On-Time Delivery Rate | On-time share of delivered orders | On Time / Delivered * 100 | sla_status, order_status | Completed set excludes cancelled orders |
| Inventory Accuracy | Share of inventory rows with non-negative net stock | Rows where stock_on_hand-stock_reserved >= 0 / inventory rows * 100 | stock_on_hand, stock_reserved | Proxy for accuracy; no physical recount field |
| Picking Productivity | Demonstration completed orders normalized to 60 minutes | Completed / max(8, selected total) * 60 | order_status | Heuristic, not measured hours |
| Stockout Frequency | Count of inventory rows with on-hand stock <= 0 | Count stock_on_hand <= 0 | stock_on_hand | Row count, not SKU-weighted demand |
| Active Exceptions | Open or investigating exceptions | Count status in Open, Investigating | status | Resolution semantics are manual |

The production KPI layer should receive timezone, store, and reporting-period context and use common identifier mappings.
