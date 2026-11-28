-- =========================================================================
-- UniMart V2 — 12 Required SQL Queries for DB Browser for SQLite Demonstration
-- Course: Combined DBMS + Full Stack Web Development
-- Database File: db.sqlite3
-- =========================================================================

-- -------------------------------------------------------------------------
-- Query 1: SELECT (Retrieve all records from a table)
-- Purpose: Inspect all available product listings currently on the marketplace.
-- -------------------------------------------------------------------------
SELECT 
    id, 
    title, 
    listing_type, 
    condition, 
    price, 
    is_available, 
    created_at
FROM item;


-- -------------------------------------------------------------------------
-- Query 2: WHERE (Filter records using a condition)
-- Purpose: Retrieve only active items listed specifically for "rent" with price below 1000.
-- -------------------------------------------------------------------------
SELECT 
    id, 
    title, 
    listing_type, 
    price, 
    rent_duration 
FROM item
WHERE listing_type = 'rent' 
  AND is_available = 1 
  AND price <= 1000.00;


-- -------------------------------------------------------------------------
-- Query 3: ORDER BY / DISTINCT (Sort records and retrieve unique values)
-- Purpose: Retrieve distinct conditions of items listed, ordered alphabetically.
-- -------------------------------------------------------------------------
SELECT DISTINCT 
    condition 
FROM item
ORDER BY condition ASC;


-- -------------------------------------------------------------------------
-- Query 4: Aggregate Functions (COUNT, SUM, AVG, MIN, MAX)
-- Purpose: Compute comprehensive pricing statistics across all listed items.
-- -------------------------------------------------------------------------
SELECT 
    COUNT(*) AS total_items,
    ROUND(AVG(price), 2) AS average_price,
    MIN(price) AS lowest_price,
    MAX(price) AS highest_price,
    ROUND(SUM(price), 2) AS total_catalog_value
FROM item
WHERE is_available = 1;


-- -------------------------------------------------------------------------
-- Query 5: GROUP BY (Summarize records by category)
-- Purpose: Count how many items belong to each category.
-- -------------------------------------------------------------------------
SELECT 
    c.name AS category_name,
    COUNT(i.id) AS total_listings,
    ROUND(AVG(i.price), 2) AS avg_category_price
FROM category c
JOIN item i ON c.id = i.category_id
GROUP BY c.id, c.name;


-- -------------------------------------------------------------------------
-- Query 6: HAVING (Filter grouped results)
-- Purpose: Find categories that have at least 1 active listing with an average price >= 100.
-- -------------------------------------------------------------------------
SELECT 
    c.name AS category_name,
    COUNT(i.id) AS listing_count,
    ROUND(AVG(i.price), 2) AS avg_price
FROM category c
JOIN item i ON c.id = i.category_id
GROUP BY c.id, c.name
HAVING COUNT(i.id) >= 1 AND AVG(i.price) >= 100.00;


-- -------------------------------------------------------------------------
-- Query 7: INNER JOIN (Retrieve related records from two tables)
-- Purpose: Fetch product listings combined with the seller's full name and Christ registration number.
-- -------------------------------------------------------------------------
SELECT 
    i.id AS item_id,
    i.title AS item_title,
    i.listing_type,
    i.price,
    sp.full_name AS seller_name,
    sp.registration_number,
    sp.department
FROM item i
INNER JOIN student_profile sp ON i.seller_id = sp.user_id;


-- -------------------------------------------------------------------------
-- Query 8: JOIN 3 Tables (Combine data across three related tables)
-- Purpose: Track transaction requests joining buyer profile, item details, and item category.
-- -------------------------------------------------------------------------
SELECT 
    tr.id AS request_id,
    tr.request_type,
    tr.status AS request_status,
    i.title AS requested_item,
    c.name AS category_name,
    sp_buyer.full_name AS buyer_name,
    sp_buyer.university_email AS buyer_email
FROM transaction_request tr
INNER JOIN item i ON tr.item_id = i.id
INNER JOIN category c ON i.category_id = c.id
INNER JOIN student_profile sp_buyer ON tr.buyer_id = sp_buyer.user_id;


-- -------------------------------------------------------------------------
-- Query 9: LEFT JOIN (Identify unmatched records)
-- Purpose: Identify categories that currently have zero listings on the campus marketplace.
-- -------------------------------------------------------------------------
SELECT 
    c.id AS category_id,
    c.name AS category_name,
    COUNT(i.id) AS items_in_category
FROM category c
LEFT JOIN item i ON c.id = i.category_id
GROUP BY c.id, c.name
ORDER BY items_in_category ASC;


-- -------------------------------------------------------------------------
-- Query 10: Subquery (Nested SELECT)
-- Purpose: Find all items priced strictly higher than the overall average marketplace price.
-- -------------------------------------------------------------------------
SELECT 
    id, 
    title, 
    listing_type, 
    price 
FROM item
WHERE price > (
    SELECT AVG(price) 
    FROM item 
    WHERE price > 0
)
ORDER BY price DESC;


-- -------------------------------------------------------------------------
-- Query 11: INSERT (Insert a test record and verify)
-- Purpose: Insert a new academic category and verify its creation in SQLite.
-- -------------------------------------------------------------------------
INSERT INTO category (name) 
VALUES ('Laboratory & Medical Supplies');

-- Verification statement:
SELECT * FROM category WHERE name = 'Laboratory & Medical Supplies';


-- -------------------------------------------------------------------------
-- Query 12: UPDATE & DELETE (Modify and delete test data with verification)
-- Purpose: Update the test category name, verify, and then safely delete it.
-- -------------------------------------------------------------------------
-- 12.A: Update
UPDATE category 
SET name = 'Lab Equipment & Supplies' 
WHERE name = 'Laboratory & Medical Supplies';

-- Verify update:
SELECT * FROM category WHERE name = 'Lab Equipment & Supplies';

-- 12.B: Delete
DELETE FROM category 
WHERE name = 'Lab Equipment & Supplies';

-- Verify deletion (should return 0 rows):
SELECT * FROM category WHERE name = 'Lab Equipment & Supplies';
