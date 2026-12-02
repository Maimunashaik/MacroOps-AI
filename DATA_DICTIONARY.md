# Data Dictionary

All operational seed data is synthetic.

| Table | Fields | Purpose |
|---|---|---|
| users | id, name, role | Application personas |
| orders | order_id, customer_ref, store_id, order_datetime, order_status, item_count, picking_start, picking_end, rider_id, rider_available, delivery_distance_km, promised_time, actual_delivery_time, sla_status | Fulfillment lifecycle |
| inventory | inventory_id, store_id, sku, stock_on_hand, stock_reserved | Store/SKU availability |
| picking | picking_id, order_id, picker_id, started_at, completed_at, items_picked | Picking activity |
| delivery | delivery_id, order_id, rider_id, dispatch_time, delivered_time, distance_km, status | Delivery activity |
| exceptions | exception_id, order_id, exception_type, severity, description, detected_time, assigned_person, status, resolution_notes, resolved_time | Operational exception workflow |
| knowledge_documents | document_id, title, source_name, section, text | Approved RAG source text |
| prediction_results | prediction_id, order_id, probability, risk_level, model_version, created_at | Demonstration risk outputs |
| audit_logs | audit_id, actor, action, details, created_at | Human-readable operational audit trail |
| chat_sessions | session_id, username, title, created_at | Copilot chat container |
| chat_messages | message_id, session_id, role, content, sources, created_at | Copilot conversation messages |
| knowledge_chunks | chunk_id, document_id, chunk_index, text | Retrieved knowledge source chunks |
