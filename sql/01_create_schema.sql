-- Stage 2: Star schema for SuperstoreDW (Microsoft SQL Server)
IF DB_ID('SuperstoreDW') IS NULL CREATE DATABASE SuperstoreDW;
GO
USE SuperstoreDW;
GO
DROP VIEW IF EXISTS vw_SalesAnalysis;
GO
DROP TABLE IF EXISTS Fact_Sales;
DROP TABLE IF EXISTS Dim_Date;
DROP TABLE IF EXISTS Dim_Customer;
DROP TABLE IF EXISTS Dim_Product;
DROP TABLE IF EXISTS Dim_Location;
DROP TABLE IF EXISTS Dim_ShipMode;
GO
CREATE TABLE Dim_Date (
    DateKey       INT          NOT NULL PRIMARY KEY,  -- yyyymmdd
    FullDate      DATE         NOT NULL UNIQUE,
    DayOfMonth    INT          NOT NULL,
    DayName       VARCHAR(10)  NOT NULL,
    MonthNumber   INT          NOT NULL,
    MonthName     VARCHAR(10)  NOT NULL,
    QuarterNumber INT          NOT NULL,
    YearNumber    INT          NOT NULL
);
CREATE TABLE Dim_Customer (
    CustomerKey  INT           NOT NULL PRIMARY KEY,
    CustomerID   VARCHAR(20)   NOT NULL UNIQUE,
    CustomerName NVARCHAR(100) NOT NULL,
    Segment      VARCHAR(20)   NOT NULL
);
CREATE TABLE Dim_Product (
    ProductKey  INT           NOT NULL PRIMARY KEY,
    ProductID   VARCHAR(20)   NOT NULL,               -- not unique in the source data
    ProductName NVARCHAR(200) NOT NULL,
    SubCategory VARCHAR(30)   NOT NULL,
    Category    VARCHAR(30)   NOT NULL
);
CREATE TABLE Dim_Location (
    LocationKey INT         NOT NULL PRIMARY KEY,
    PostalCode  CHAR(5)     NOT NULL,
    City        VARCHAR(50) NOT NULL,
    State       VARCHAR(50) NOT NULL,
    Region      VARCHAR(20) NOT NULL,
    Country     VARCHAR(50) NOT NULL
);
CREATE TABLE Dim_ShipMode (
    ShipModeKey INT         NOT NULL PRIMARY KEY,
    ShipMode    VARCHAR(30) NOT NULL UNIQUE
);
-- Grain: one row per product line within an order
CREATE TABLE Fact_Sales (
    SalesKey       INT           NOT NULL PRIMARY KEY, -- source Row ID
    OrderID        VARCHAR(20)   NOT NULL,             -- degenerate dimension
    OrderDateKey   INT           NOT NULL REFERENCES Dim_Date(DateKey),
    ShipDateKey    INT           NOT NULL REFERENCES Dim_Date(DateKey),
    CustomerKey    INT           NOT NULL REFERENCES Dim_Customer(CustomerKey),
    ProductKey     INT           NOT NULL REFERENCES Dim_Product(ProductKey),
    LocationKey    INT           NOT NULL REFERENCES Dim_Location(LocationKey),
    ShipModeKey    INT           NOT NULL REFERENCES Dim_ShipMode(ShipModeKey),
    Sales          DECIMAL(12,4) NOT NULL,
    Quantity       INT           NOT NULL,
    Discount       DECIMAL(4,2)  NOT NULL,
    Profit         DECIMAL(12,4) NOT NULL,
    IsRepeatedLine SMALLINT      NOT NULL
);
GO
CREATE INDEX IX_Fact_OrderDate ON Fact_Sales(OrderDateKey);
CREATE INDEX IX_Fact_Customer  ON Fact_Sales(CustomerKey);
CREATE INDEX IX_Fact_Product   ON Fact_Sales(ProductKey);
CREATE INDEX IX_Fact_Location  ON Fact_Sales(LocationKey);
GO
-- Flat view for Python / Power BI users
CREATE VIEW vw_SalesAnalysis AS
SELECT f.SalesKey, f.OrderID,
       od.FullDate AS OrderDate, sd.FullDate AS ShipDate,
       od.YearNumber, od.QuarterNumber, od.MonthNumber, od.MonthName,
       c.CustomerID, c.CustomerName, c.Segment,
       p.ProductID, p.ProductName, p.SubCategory, p.Category,
       l.PostalCode, l.City, l.State, l.Region, l.Country,
       s.ShipMode,
       f.Sales, f.Quantity, f.Discount, f.Profit
FROM Fact_Sales f
JOIN Dim_Date     od ON od.DateKey     = f.OrderDateKey
JOIN Dim_Date     sd ON sd.DateKey     = f.ShipDateKey
JOIN Dim_Customer c  ON c.CustomerKey  = f.CustomerKey
JOIN Dim_Product  p  ON p.ProductKey   = f.ProductKey
JOIN Dim_Location l  ON l.LocationKey  = f.LocationKey
JOIN Dim_ShipMode s  ON s.ShipModeKey  = f.ShipModeKey;
GO
