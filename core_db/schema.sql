-- PostgreSQL reference schema. Application migrations are represented by SQLAlchemy metadata for the MVP.
CREATE TABLE pipeline_segments (id VARCHAR(50) PRIMARY KEY, name VARCHAR(100) NOT NULL, budget NUMERIC(15,2) NOT NULL CHECK (budget >= 0));
CREATE TABLE ingestion_runs (id BIGSERIAL PRIMARY KEY, file_name VARCHAR(255) NOT NULL, file_sha256 CHAR(64) NOT NULL, started_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP, rows_parsed INT NOT NULL DEFAULT 0, rows_inserted INT NOT NULL DEFAULT 0, rows_skipped INT NOT NULL DEFAULT 0, rows_rejected INT NOT NULL DEFAULT 0);
CREATE TABLE vouchers (id BIGSERIAL PRIMARY KEY, tally_guid VARCHAR(100) UNIQUE NOT NULL, voucher_num VARCHAR(50) NOT NULL, voucher_type VARCHAR(50) NOT NULL, entry_date DATE NOT NULL, party_ledger VARCHAR(100), run_id BIGINT NOT NULL REFERENCES ingestion_runs(id));
CREATE TABLE voucher_lines (id BIGSERIAL PRIMARY KEY, voucher_id BIGINT NOT NULL REFERENCES vouchers(id) ON DELETE CASCADE, ledger_name VARCHAR(100) NOT NULL, segment_id VARCHAR(50) REFERENCES pipeline_segments(id), debit NUMERIC(15,2) NOT NULL DEFAULT 0 CHECK(debit >= 0), credit NUMERIC(15,2) NOT NULL DEFAULT 0 CHECK(credit >= 0), CHECK ((debit = 0) <> (credit = 0)));
CREATE TABLE rejected_records (id BIGSERIAL PRIMARY KEY, run_id BIGINT NOT NULL REFERENCES ingestion_runs(id), tally_guid VARCHAR(100), reason_code VARCHAR(50) NOT NULL, reason_text TEXT NOT NULL, raw_xml TEXT NOT NULL);
CREATE INDEX idx_voucher_lines_segment ON voucher_lines(segment_id);
CREATE INDEX idx_vouchers_date ON vouchers(entry_date);
