from alembic import op

revision = "001"
down_revision = None


def upgrade():
    for stmt in SQL.split(";"):
        if stmt.strip():
            op.execute(stmt)


SQL = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE customers(id int primary key, name text not null);
CREATE TABLE products(id int primary key, name text not null);
CREATE TABLE orders(id text primary key, customer int references customers, status text not null, delivered date, refunded boolean default false);
CREATE TABLE order_items(order_id text references orders, product int references products, primary key(order_id,product));
CREATE TABLE sessions(id uuid primary key, token_hash text unique not null, customer int references customers, expires timestamptz default now()+interval '24 hours');
CREATE TABLE conversations(id uuid primary key, session_id uuid references sessions, summary text default '', outcome text, last_order text, created timestamptz default now());
CREATE INDEX by_session ON conversations(session_id);
CREATE TABLE messages(id bigserial primary key, conversation uuid references conversations, request uuid not null, body text not null, response jsonb not null, created timestamptz default now(),unique(conversation,request));
CREATE TABLE tickets(id bigserial primary key, conversation uuid references conversations,category text,priority text,summary text,status text default 'open' check(status in ('open','reviewing','closed')),created timestamptz default now());
CREATE UNIQUE INDEX open_issue ON tickets(conversation,category) WHERE status <> 'closed';
CREATE TABLE audit_events(id bigserial primary key, conversation uuid references conversations, request uuid,event jsonb, created timestamptz default now());
CREATE VIEW tool_calls AS SELECT * FROM audit_events WHERE event ? 'tool';
CREATE TABLE llm_usage(id bigserial primary key,conversation uuid references conversations,request uuid,provider text,model text,elapsed_ms int,tokens jsonb);
CREATE TABLE knowledge_documents(id text primary key,version int,title text);
CREATE TABLE knowledge_chunks(id text primary key, document text references knowledge_documents,body text,embedding vector(64));
INSERT INTO customers VALUES (1,'Sam Demo'),(2,'Alex Demo');
INSERT INTO products VALUES (1,'Arc headphones'),(2,'Cove speaker');
INSERT INTO orders VALUES ('ORD-1042',1,'delivered',current_date-10,false),('ORD-1043',1,'shipped',null,false),('ORD-1044',1,'delivered',current_date-45,false),('ORD-1045',1,'delivered',current_date-4,true),('ORD-9000',2,'processing',null,false);
INSERT INTO order_items SELECT id,case when id='ORD-1043' then 2 else 1 end FROM orders;
"""
