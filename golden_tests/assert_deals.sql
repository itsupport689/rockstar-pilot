DO $test$
DECLARE
    c record; totals record; observed boolean; finding record; err_constraint text;
    before_history jsonb; after_history jsonb;
BEGIN
    SELECT jsonb_agg(to_jsonb(h) ORDER BY deal_id) INTO before_history FROM pilot.archived_signings h;
    FOR c IN SELECT * FROM oracle ORDER BY id LOOP
        SELECT * INTO STRICT totals FROM pilot.received_as_of(c.id, c.at_time);
        IF (totals.deposit_cents, totals.rent_cents) IS DISTINCT FROM (c.deposit, c.rent) THEN
            RAISE EXCEPTION '%: wrong as-of totals: %', c.id, totals;
        END IF;
        observed := true;
        BEGIN
            -- Direct insert: there is no UI validation in front of the trigger.
            INSERT INTO pilot.signings VALUES(c.id, c.at_time);
        EXCEPTION WHEN check_violation THEN
            GET STACKED DIAGNOSTICS err_constraint = CONSTRAINT_NAME;
            IF err_constraint IS DISTINCT FROM 'r2_funds_at_signing' THEN RAISE; END IF;
            observed := false;
        END;
        IF observed IS DISTINCT FROM c.may_sign OR
           EXISTS(SELECT 1 FROM pilot.signings WHERE deal_id=c.id) IS DISTINCT FROM c.may_sign THEN
            RAISE EXCEPTION '%: expected signing %, got %', c.id,c.may_sign,observed;
        END IF;
        IF c.historic IS NOT NULL THEN
            SELECT * INTO STRICT finding FROM pilot.historical_review WHERE deal_id=c.id;
            IF finding.disposition IS DISTINCT FROM c.historic OR finding.signed_at IS DISTINCT FROM c.at_time
               OR (finding.deposit_cents, finding.rent_cents) IS DISTINCT FROM (c.deposit, c.rent) THEN
                RAISE EXCEPTION '%: bad historical evidence: %', c.id, finding;
            END IF;
        END IF;
    END LOOP;
    IF NOT EXISTS (SELECT 1 FROM pilot.historical_review WHERE deal_id='FILE-A'
        AND deal_outcome='Completed' AND collection_status='Partial' AND payout_status='Pending'
        AND commission_owed_cents=35000 AND proposed_record IS NULL) THEN
        RAISE EXCEPTION 'File A: legitimate commission balance must not propose a correction';
    END IF;
    IF NOT EXISTS (SELECT 1 FROM pilot.historical_review WHERE deal_id='FILE-B'
        AND proposed_record->>'rule_id'='R2'
        AND (proposed_record->>'observed_signed_at')::timestamptz='2030-01-10 12:00Z'::timestamptz
        AND (proposed_record->>'first_month_short_cents')::bigint=100
        AND next_receipt_at='2030-01-11 12:00Z'::timestamptz) THEN
        RAISE EXCEPTION 'File B: missing dated $1 discrepancy, later receipt or proposed record';
    END IF;
    SELECT jsonb_agg(to_jsonb(h) ORDER BY deal_id) INTO after_history FROM pilot.archived_signings h;
    IF before_history IS DISTINCT FROM after_history OR jsonb_array_length(after_history) <> 2
       OR (SELECT count(*) FROM pilot.historical_review) <> 2 THEN
        RAISE EXCEPTION 'history changed during inspection';
    END IF;
END
$test$;
