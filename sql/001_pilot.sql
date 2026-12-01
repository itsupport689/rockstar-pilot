-- Fresh disposable database only. Amounts are exact integer cents. No external extensions.
BEGIN;
CREATE SCHEMA pilot;
CREATE TABLE pilot.deals (
    deal_id text PRIMARY KEY,
    deposit_due_cents bigint NOT NULL CHECK (deposit_due_cents >= 0),
    rent_due_cents bigint NOT NULL CHECK (rent_due_cents >= 0),
    deal_outcome text NOT NULL, collection_status text NOT NULL, payout_status text NOT NULL,
    commission_owed_cents bigint NOT NULL CHECK (commission_owed_cents >= 0)
);

-- Synthetic receipt events only. No refunds, netting, or transfer policy inferred.
CREATE TABLE pilot.receipts (
    deal_id text NOT NULL REFERENCES pilot.deals,
    receipt_no integer NOT NULL,
    kind text NOT NULL CHECK (kind IN ('deposit','first_month')),
    cents bigint NOT NULL CHECK (cents >= 0),
    received_at timestamptz NOT NULL,
    PRIMARY KEY (deal_id, receipt_no)
);

CREATE TABLE pilot.signings (
    deal_id text PRIMARY KEY REFERENCES pilot.deals,
    signed_at timestamptz NOT NULL
);
-- Imported observations are evidence only. Inserting here cannot create a signing.
CREATE TABLE pilot.archived_signings (
    deal_id text PRIMARY KEY REFERENCES pilot.deals,
    signed_at timestamptz NOT NULL
);

CREATE FUNCTION pilot.received_as_of(p_id text, p_time timestamptz)
RETURNS TABLE(deposit_cents numeric, rent_cents numeric)
LANGUAGE sql STABLE AS $$
    SELECT coalesce(sum(cents) FILTER (WHERE kind='deposit'), 0),
           coalesce(sum(cents) FILTER (WHERE kind='first_month'), 0)
    FROM pilot.receipts WHERE deal_id=p_id AND received_at<=p_time
$$;

CREATE FUNCTION pilot.check_signing() RETURNS trigger LANGUAGE plpgsql AS $$
DECLARE terms pilot.deals%ROWTYPE; actual record;
BEGIN
    SELECT * INTO STRICT terms FROM pilot.deals WHERE deal_id=NEW.deal_id FOR UPDATE;
    SELECT * INTO STRICT actual FROM pilot.received_as_of(NEW.deal_id, NEW.signed_at);
    IF actual.deposit_cents < terms.deposit_due_cents OR actual.rent_cents < terms.rent_due_cents THEN
        RAISE EXCEPTION 'R2: payments insufficient at signing'
            USING ERRCODE='23514', CONSTRAINT='r2_funds_at_signing',
            DETAIL=format('deal=%s as_of=%s deposit=%s/%s first_month=%s/%s (cents)',
                NEW.deal_id, NEW.signed_at, actual.deposit_cents, terms.deposit_due_cents,
                actual.rent_cents, terms.rent_due_cents);
    END IF;
    RETURN NEW;
END $$;
CREATE TRIGGER r2_before_signing BEFORE INSERT ON pilot.signings
FOR EACH ROW EXECUTE FUNCTION pilot.check_signing();

-- Preserve dated observations and receipts. Corrections are separate proposals, never rewrites.
CREATE FUNCTION pilot.preserve_event() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN RAISE EXCEPTION 'pilot event history is append-only'; END $$;
CREATE TRIGGER keep_signing BEFORE UPDATE OR DELETE ON pilot.signings
FOR EACH ROW EXECUTE FUNCTION pilot.preserve_event();
CREATE TRIGGER keep_archive BEFORE UPDATE OR DELETE ON pilot.archived_signings
FOR EACH ROW EXECUTE FUNCTION pilot.preserve_event();
CREATE TRIGGER keep_receipt BEFORE UPDATE OR DELETE ON pilot.receipts
FOR EACH ROW EXECUTE FUNCTION pilot.preserve_event();

CREATE VIEW pilot.historical_review AS
WITH audit AS (
    SELECT h.deal_id,h.signed_at,d.deal_outcome,d.collection_status,d.payout_status,
        d.commission_owed_cents,d.deposit_due_cents,d.rent_due_cents,t.deposit_cents,t.rent_cents,
        greatest(d.deposit_due_cents-t.deposit_cents,0) AS deposit_short,
        greatest(d.rent_due_cents-t.rent_cents,0) AS rent_short,
        (SELECT min(r.received_at) FROM pilot.receipts r
         WHERE r.deal_id=h.deal_id AND r.received_at>h.signed_at) AS next_receipt_at
    FROM pilot.archived_signings h JOIN pilot.deals d USING(deal_id)
    CROSS JOIN LATERAL pilot.received_as_of(h.deal_id,h.signed_at) t
)
SELECT audit.*,
    CASE WHEN deposit_short>0 OR rent_short>0 THEN 'FLAG_PROPOSE_CORRECTION'
         ELSE 'NO_DEFECT' END AS disposition,
    CASE WHEN deposit_short>0 OR rent_short>0 THEN jsonb_build_object(
        'kind','proposed_correction','source','archived_signings','deal_id',deal_id,
        'rule_id','R2','observed_signed_at',signed_at,'deposit_short_cents',deposit_short,
        'first_month_short_cents',rent_short,'next_receipt_at',next_receipt_at)
    END AS proposed_record
FROM audit;
COMMIT;
