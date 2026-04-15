-- ============================================================
-- Database: miniproject
-- E-Commerce Schema with Stored Procedures, Functions, Triggers
-- ============================================================

CREATE DATABASE IF NOT EXISTS miniproject;
USE miniproject;

-- 1. Tables --------------------------------------------------------------
CREATE TABLE Admin (
    admin_id INT PRIMARY KEY,
    password VARCHAR(100) NOT NULL
);

CREATE TABLE Seller (
    seller_id INT PRIMARY KEY,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL,
    admin_id INT,
    FOREIGN KEY (admin_id)
        REFERENCES Admin(admin_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE Customer (
    user_id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    email VARCHAR(100) UNIQUE NOT NULL,
    password VARCHAR(100) NOT NULL,
    address VARCHAR(255),
    phone VARCHAR(15)
);

CREATE TABLE Product (
    product_id INT PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    price DECIMAL(10,2) NOT NULL,
    description TEXT,
    stock_quantity INT DEFAULT 0,
    rating DECIMAL(2,1),
    seller_id INT,
    FOREIGN KEY (seller_id)
        REFERENCES Seller(seller_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE `Order` (
    order_id INT PRIMARY KEY,
    order_status VARCHAR(50),
    order_date DATE,
    user_id INT,
    FOREIGN KEY (user_id)
        REFERENCES Customer(user_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE Payment (
    payment_id INT PRIMARY KEY,
    order_id INT,
    payment_method VARCHAR(50),
    transaction_status VARCHAR(50),
    FOREIGN KEY (order_id)
        REFERENCES `Order`(order_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

CREATE TABLE Order_Product (
    order_id INT,
    product_id INT,
    quantity INT NOT NULL,
    PRIMARY KEY (order_id, product_id),
    FOREIGN KEY (order_id)
        REFERENCES `Order`(order_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE,
    FOREIGN KEY (product_id)
        REFERENCES Product(product_id)
        ON DELETE CASCADE
        ON UPDATE CASCADE
);

-- 2. Stored Procedures ---------------------------------------------------
DELIMITER $$

CREATE PROCEDURE GetCustomerOrderCounts()
BEGIN
    DECLARE v_user_id   INT;
    DECLARE v_name      VARCHAR(100);
    DECLARE v_count     INT;
    DECLARE done INT DEFAULT 0;
    DECLARE cur CURSOR FOR
        SELECT user_id, name FROM Customer;
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = 1;

    OPEN cur;
    read_loop: LOOP
        FETCH cur INTO v_user_id, v_name;
        IF done THEN LEAVE read_loop; END IF;

        SELECT COUNT(*) INTO v_count
        FROM `Order`
        WHERE user_id = v_user_id;

        SELECT v_user_id AS user_id,
               v_name    AS customer_name,
               v_count   AS total_orders;
    END LOOP;
    CLOSE cur;
END $$

CREATE PROCEDURE GetLowStockProducts(IN p_threshold INT)
BEGIN
    DECLARE v_product_id INT;
    DECLARE v_name       VARCHAR(100);
    DECLARE v_stock      INT;
    DECLARE v_price      DECIMAL(10,2);
    DECLARE done INT DEFAULT 0;
    DECLARE cur CURSOR FOR
        SELECT product_id, name, stock_quantity, price
        FROM Product
        WHERE stock_quantity < p_threshold;
    DECLARE CONTINUE HANDLER FOR NOT FOUND SET done = 1;

    OPEN cur;
    read_loop: LOOP
        FETCH cur INTO v_product_id, v_name, v_stock, v_price;
        IF done THEN LEAVE read_loop; END IF;

        SELECT v_product_id AS product_id,
               v_name       AS product_name,
               v_stock      AS stock_quantity,
               v_price      AS price;
    END LOOP;
    CLOSE cur;
END $$

DELIMITER ;

-- 3. Functions -----------------------------------------------------------
DELIMITER $$

CREATE FUNCTION GetOrderRevenue(p_order_id INT)
RETURNS DECIMAL(12,2)
DETERMINISTIC
BEGIN
    DECLARE v_total DECIMAL(12,2);
    SELECT IFNULL(SUM(op.quantity * p.price), 0)
    INTO v_total
    FROM Order_Product op
    JOIN Product p ON op.product_id = p.product_id
    WHERE op.order_id = p_order_id;
    RETURN v_total;
END $$

CREATE FUNCTION GetSellerRevenue(p_seller_id INT)
RETURNS DECIMAL(12,2)
DETERMINISTIC
BEGIN
    DECLARE v_total DECIMAL(12,2);
    SELECT IFNULL(SUM(op.quantity * p.price), 0)
    INTO v_total
    FROM Product p
    JOIN Order_Product op ON p.product_id = op.product_id
    JOIN `Order` o ON op.order_id = o.order_id
    WHERE p.seller_id = p_seller_id
      AND o.order_status = 'Completed';
    RETURN v_total;
END $$

DELIMITER ;

-- 4. Triggers ------------------------------------------------------------
DELIMITER $$

CREATE TRIGGER reduce_stock
AFTER INSERT ON Order_Product
FOR EACH ROW
BEGIN
    UPDATE Product
    SET stock_quantity = stock_quantity - NEW.quantity
    WHERE product_id = NEW.product_id;
END $$

CREATE TRIGGER update_order_status
AFTER INSERT ON Payment
FOR EACH ROW
BEGIN
    IF NEW.transaction_status = 'Success' THEN
        UPDATE `Order`
        SET order_status = 'Completed'
        WHERE order_id = NEW.order_id;
    END IF;
END $$

DELIMITER ;

-- 5. Seed Data -----------------------------------------------------------
INSERT INTO Admin (admin_id, password) VALUES (1, 'admin123');

INSERT INTO Seller (seller_id, email, password, admin_id) VALUES
(1, 'techstore@example.com',   'seller123', 1),
(2, 'fashionhub@example.com',  'seller456', 1),
(3, 'homegoods@example.com',   'seller789', 1);

INSERT INTO Product (product_id, name, price, description, stock_quantity, rating, seller_id) VALUES
(1,  'Wireless Bluetooth Headphones',   79.99,  'Premium noise-cancelling over-ear headphones with 30-hour battery life and deep bass. Compatible with all Bluetooth devices.', 45, 4.5, 1),
(2,  'Smartphone Stand & Charger',      34.99,  'Adjustable aluminum phone stand with built-in 15W fast wireless charging pad. Works with all Qi-enabled devices.', 120, 4.2, 1),
(3,  'Mechanical Gaming Keyboard',      129.99, 'RGB backlit mechanical keyboard with Cherry MX Blue switches, programmable macros, and detachable wrist rest.', 30, 4.7, 1),
(4,  'USB-C Hub 7-in-1',                49.99,  'Compact USB-C hub featuring HDMI 4K, 3x USB 3.0, SD/TF card reader, and 100W PD charging passthrough.', 80, 4.3, 1),
(5,  'Portable SSD 1TB',                89.99,  'Ultra-fast portable solid state drive with USB 3.2 Gen 2 interface. Read speeds up to 1050MB/s. Shock resistant.', 60, 4.6, 1),
(6,  'Cotton Crew Neck T-Shirt',        19.99,  '100% organic cotton t-shirt with reinforced stitching. Pre-shrunk fabric available in 12 colors.', 200, 4.1, 2),
(7,  'Slim Fit Denim Jeans',            59.99,  'Classic five-pocket slim fit jeans made from premium stretch denim. Machine washable, retains shape after multiple washes.', 150, 4.4, 2),
(8,  'Running Shoes – Ultralight',      99.99,  'Breathable mesh upper with responsive foam midsole. Ideal for daily training and long-distance runs.', 75, 4.5, 2),
(9,  'Canvas Backpack',                 44.99,  'Water-resistant waxed canvas backpack with padded laptop compartment (fits up to 15.6"), multiple organizer pockets.', 90, 4.3, 2),
(10, 'Aviator Sunglasses',              29.99,  'Polarized UV400 aviator sunglasses with lightweight metal frame and spring hinges for all-day comfort.', 110, 4.0, 2),
(11, 'Stainless Steel Water Bottle',    24.99,  'Double-wall vacuum insulated 750ml bottle. Keeps drinks cold for 24hrs or hot for 12hrs. BPA-free.', 180, 4.6, 3),
(12, 'Ceramic Non-Stick Pan Set',       69.99,  '3-piece ceramic coated frying pan set (8", 10", 12"). PFOA-free, oven safe up to 450°F. Ergonomic handles.', 40, 4.4, 3),
(13, 'Memory Foam Pillow',              39.99,  'Contoured cervical memory foam pillow with cooling gel layer and breathable bamboo cover. Hypoallergenic.', 95, 4.5, 3),
(14, 'LED Desk Lamp',                   32.99,  'Adjustable LED desk lamp with 5 brightness levels, 3 color temperatures, USB charging port, and one-hour auto-off timer.', 65, 4.2, 3),
(15, 'Aromatherapy Diffuser',           27.99,  'Ultrasonic essential oil diffuser with 300ml capacity, 7-color LED mood lighting, and programmable mist intervals.', 55, 4.3, 3),
(16, '4K Action Camera',                149.99, 'Waterproof action camera with 4K/60fps recording, electronic image stabilization, and touchscreen display. Includes mounting kit.', 3, 4.7, 1),
(17, 'Wireless Earbuds Pro',            59.99,  'True wireless earbuds with active noise cancellation, transparency mode, and 8-hour battery life per charge.', 5, 4.4, 1),
(18, 'Smart Watch Band',                14.99,  'Replacement silicone sport band compatible with popular smartwatches. Breathable design with secure pin-and-tuck closure.', 2, 3.9, 2);

INSERT INTO Customer (user_id, name, email, password, address, phone) VALUES
(1, 'Prateek Kumar',  'prateek@example.com',  'pass123',  '123 Main Street, Bangalore', '9876543210'),
(2, 'Ananya Sharma',  'ananya@example.com',   'pass456',  '456 Park Avenue, Delhi',     '9876543211');
