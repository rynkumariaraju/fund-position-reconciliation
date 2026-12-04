-- Position reconciliation: custodian vs book of record, keyed on fund_id + cusip.
-- Tolerances: quantity must match exactly; market value within $1.00.
-- Run after the two source tables are loaded.

DROP TABLE IF EXISTS recon_results;
CREATE TABLE recon_results AS
WITH joined AS (
    SELECT
        COALESCE(c.fund_id, b.fund_id)           AS fund_id,
        COALESCE(c.cusip, b.cusip)               AS cusip,
        c.security_name                          AS security_name,
        CAST(c.quantity AS REAL)                 AS custodian_qty,
        CAST(b.quantity AS REAL)                 AS book_qty,
        CAST(c.price AS REAL)                    AS custodian_price,
        CAST(b.price AS REAL)                    AS book_price,
        CAST(c.market_value AS REAL)             AS custodian_mv,
        CAST(b.market_value AS REAL)             AS book_mv,
        CASE WHEN c.cusip IS NULL THEN 1 ELSE 0 END AS missing_at_custodian,
        CASE WHEN b.cusip IS NULL THEN 1 ELSE 0 END AS missing_in_book
    FROM custodian_positions c
    FULL OUTER JOIN book_positions b
      ON c.fund_id = b.fund_id AND c.cusip = b.cusip
)
SELECT
    fund_id,
    cusip,
    security_name,
    custodian_qty,
    book_qty,
    ROUND(COALESCE(custodian_qty, 0) - COALESCE(book_qty, 0), 2)      AS qty_diff,
    custodian_price,
    book_price,
    custodian_mv,
    book_mv,
    ROUND(COALESCE(custodian_mv, 0) - COALESCE(book_mv, 0), 2)        AS mv_diff,
    CASE
        WHEN missing_in_book = 1       THEN 'MISSING_IN_BOOK'
        WHEN missing_at_custodian = 1  THEN 'MISSING_AT_CUSTODIAN'
        WHEN ABS(COALESCE(custodian_qty,0) - COALESCE(book_qty,0)) > 0      THEN 'QUANTITY_BREAK'
        WHEN ABS(COALESCE(custodian_mv,0) - COALESCE(book_mv,0)) > 1.00     THEN 'VALUE_BREAK'
        ELSE 'MATCHED'
    END AS break_type,
    CASE
        WHEN missing_in_book = 1       THEN 'Held at custodian, no book position'
        WHEN missing_at_custodian = 1  THEN 'In book, not held at custodian'
        WHEN ABS(COALESCE(custodian_qty,0) - COALESCE(book_qty,0)) > 0
             THEN 'Quantity differs; check trade bookings and settlements'
        WHEN ABS(COALESCE(custodian_mv,0) - COALESCE(book_mv,0)) > 1.00
             THEN 'Market value differs beyond $1.00; check price source'
        ELSE ''
    END AS comment
FROM joined;

DROP TABLE IF EXISTS recon_summary;
CREATE TABLE recon_summary AS
SELECT
    fund_id,
    COUNT(*)                                                    AS positions_compared,
    SUM(CASE WHEN break_type = 'MATCHED' THEN 1 ELSE 0 END)     AS matched,
    SUM(CASE WHEN break_type <> 'MATCHED' THEN 1 ELSE 0 END)    AS breaks,
    ROUND(SUM(ABS(COALESCE(mv_diff, 0))), 2)                    AS gross_mv_difference
FROM recon_results
GROUP BY fund_id;
