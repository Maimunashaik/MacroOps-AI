# Database Schema

SQLite database: `data/macroops.db`

## Tables

- `users`
- `orders`
- `inventory`
- `picking`
- `delivery`
- `exceptions`
- `knowledge_documents`
- `prediction_results`
- `audit_logs`
- `chat_sessions`
- `chat_messages`
- `knowledge_chunks`

The order table uses `order_id` as primary key. Picking, delivery, exception, and prediction rows reference orders. Production foreign-key constraints should be enabled and enforced by migrations.
