# Model Documentation

The SLA risk pipeline uses a logistic-regression demonstration trained on the synthetic `orders` table.

Features:
- item_count
- delivery_distance_km
- rider_available

Target:
- `sla_status == Breached`

The pipeline uses stratified train/test splitting and reports precision, recall, F1, and ROC-AUC.

It has not been validated on real operations data and must not be used for consequential decisions.
