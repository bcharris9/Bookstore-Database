-- mysql -u root -p        

`
DROP TABLE Order_Items;
DROP TABLE Orders;
DROP TABLE Cart;
DROP TABLE Books;
DROP TABLE Users;
`

CREATE TABLE Users (
    user_id INT AUTO_INCREMENT PRIMARY KEY,  
    username VARCHAR(255) NOT NULL UNIQUE,
    email VARCHAR(255) NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    is_manager BOOLEAN NOT NULL DEFAULT FALSE
);

CREATE TABLE Books (
    book_id INT AUTO_INCREMENT PRIMARY KEY, 
    book_title VARCHAR(255) NOT NULL,
    author VARCHAR(255) NOT NULL,
    price_buy DECIMAL(10, 2) NOT NULL CHECK (price_buy >= 0),
    price_rent DECIMAL(10, 2) NOT NULL CHECK (price_rent >= 0),
    quantity_available INT NOT NULL DEFAULT 0 CHECK (quantity_available >= 0)
);

CREATE TABLE Orders (
    order_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,  
    order_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,  
    total_amount DECIMAL(10,2) NOT NULL,
    is_paid BOOLEAN NOT NULL DEFAULT FALSE,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE 
);

CREATE TABLE Order_Items (
    order_item_id INT AUTO_INCREMENT PRIMARY KEY,
    order_id INT NOT NULL,
    book_id INT NOT NULL, 
    is_rental BOOLEAN, 
    quantity INT NOT NULL DEFAULT 1 CHECK (quantity > 0),
    FOREIGN KEY (order_id) REFERENCES Orders(order_id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES Books(book_id) ON DELETE CASCADE
);

CREATE TABLE Cart (
    cart_item_id INT AUTO_INCREMENT PRIMARY KEY,
    user_id INT NOT NULL,
    book_id INT NOT NULL,
    quantity INT NOT NULL DEFAULT 1,
    is_rental BOOLEAN NOT NULL DEFAULT FALSE,
    reserved_until DATETIME NULL DEFAULT NULL,
    FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE,
    FOREIGN KEY (book_id) REFERENCES Books(book_id) ON DELETE CASCADE,
    INDEX idx_cart_user_expiry (user_id, reserved_until)
);
