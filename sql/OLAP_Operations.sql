USE SuperstoreDW;
GO

-- 1. SLICE
-- Business Question:
-- What were the total sales, profit, and number of orders in 2017?

SELECT
    d.YearNumber,
    SUM(f.Sales) AS TotalSales,
    SUM(f.Profit) AS TotalProfit,
    COUNT(DISTINCT f.OrderID) AS TotalOrders,
    COUNT(*) AS NumberOfRecords
FROM Fact_Sales AS f
INNER JOIN Dim_Date AS d
    ON f.OrderDateKey = d.DateKey
WHERE d.YearNumber = 2017
GROUP BY d.YearNumber;
GO

-- 2. DICE
-- Business Question:
-- How did Technology and Office Supplies compare in the East and West
-- regions during Q3 and Q4 of 2016 and 2017?

SELECT
    d.YearNumber,
    d.QuarterNumber,
    l.Region,
    p.Category,
    SUM(f.Sales) AS TotalSales,
    SUM(f.Profit) AS TotalProfit,
    COUNT(DISTINCT f.OrderID) AS TotalOrders
FROM Fact_Sales AS f
INNER JOIN Dim_Date AS d ON f.OrderDateKey = d.DateKey
INNER JOIN Dim_Product AS p ON f.ProductKey = p.ProductKey
INNER JOIN Dim_Location AS l ON f.LocationKey = l.LocationKey
WHERE d.YearNumber IN (2016, 2017)
  AND d.QuarterNumber IN (3, 4)
  AND p.Category IN ('Technology', 'Office Supplies')
  AND l.Region IN ('East', 'West')
GROUP BY d.YearNumber, d.QuarterNumber, l.Region, p.Category
ORDER BY d.YearNumber, d.QuarterNumber, l.Region, p.Category;
GO

-- 3. ROLL-UP
-- Day -> Month -> Quarter -> Year

SELECT
    d.YearNumber,
    d.QuarterNumber,
    d.MonthNumber,
    d.FullDate,
    SUM(f.Sales) AS TotalSales,
    SUM(f.Profit) AS TotalProfit,
    COUNT(DISTINCT f.OrderID) AS TotalOrders
FROM Fact_Sales AS f
INNER JOIN Dim_Date AS d ON f.OrderDateKey = d.DateKey
GROUP BY ROLLUP (d.YearNumber, d.QuarterNumber, d.MonthNumber, d.FullDate)
ORDER BY d.YearNumber, d.QuarterNumber, d.MonthNumber, d.FullDate;
GO

-- Product -> Category

SELECT
    p.Category,
    p.ProductName,
    SUM(f.Sales) AS TotalSales,
    SUM(f.Profit) AS TotalProfit,
    COUNT(DISTINCT f.OrderID) AS TotalOrders
FROM Fact_Sales AS f
INNER JOIN Dim_Product AS p ON f.ProductKey = p.ProductKey
GROUP BY ROLLUP (p.Category, p.ProductName)
ORDER BY p.Category, p.ProductName;
GO

-- Additional multidimensional summary using CUBE.
-- GROUPING() identifies subtotal and grand-total rows.

SELECT
    CASE WHEN GROUPING(d.YearNumber) = 1
         THEN 'All Years' ELSE CAST(d.YearNumber AS VARCHAR(4)) END AS YearLevel,
    CASE WHEN GROUPING(l.Region) = 1
         THEN 'All Regions' ELSE l.Region END AS RegionLevel,
    CASE WHEN GROUPING(p.Category) = 1
         THEN 'All Categories' ELSE p.Category END AS CategoryLevel,
    SUM(f.Sales) AS TotalSales,
    SUM(f.Profit) AS TotalProfit,
    COUNT(DISTINCT f.OrderID) AS TotalOrders
FROM Fact_Sales AS f
INNER JOIN Dim_Date AS d ON f.OrderDateKey = d.DateKey
INNER JOIN Dim_Location AS l ON f.LocationKey = l.LocationKey
INNER JOIN Dim_Product AS p ON f.ProductKey = p.ProductKey
GROUP BY CUBE (d.YearNumber, l.Region, p.Category)
ORDER BY
    GROUPING(d.YearNumber), d.YearNumber,
    GROUPING(l.Region), l.Region,
    GROUPING(p.Category), p.Category;
GO

-- 4. DRILL-DOWN
-- Find the weakest Region-Category combination and its lowest-profit product.

WITH RegionCategoryProfit AS (
    SELECT l.Region, p.Category, SUM(f.Profit) AS TotalProfit
    FROM Fact_Sales AS f
    INNER JOIN Dim_Product AS p ON f.ProductKey = p.ProductKey
    INNER JOIN Dim_Location AS l ON f.LocationKey = l.LocationKey
    GROUP BY l.Region, p.Category
),
ProblemRegionCategory AS (
    SELECT TOP (1) Region, Category
    FROM RegionCategoryProfit
    ORDER BY TotalProfit ASC
),
ProductProfit AS (
    SELECT
        l.Region, p.Category, p.ProductName,
        SUM(f.Sales) AS TotalSales,
        SUM(f.Profit) AS TotalProfit,
        COUNT(DISTINCT f.OrderID) AS TotalOrders
    FROM Fact_Sales AS f
    INNER JOIN Dim_Product AS p ON f.ProductKey = p.ProductKey
    INNER JOIN Dim_Location AS l ON f.LocationKey = l.LocationKey
    INNER JOIN ProblemRegionCategory AS prc
        ON prc.Region = l.Region AND prc.Category = p.Category
    GROUP BY l.Region, p.Category, p.ProductName
),
ProblemProduct AS (
    SELECT TOP (1) Region, Category, ProductName
    FROM ProductProfit
    ORDER BY TotalProfit ASC
)
SELECT pp.Region, pp.Category, pp.ProductName,
       pp.TotalSales, pp.TotalProfit, pp.TotalOrders
FROM ProductProfit AS pp
INNER JOIN ProblemProduct AS p
    ON p.Region = pp.Region
   AND p.Category = pp.Category
   AND p.ProductName = pp.ProductName;
GO

-- Drill down to the individual order lines for the selected product.

WITH RegionCategoryProfit AS (
    SELECT l.Region, p.Category, SUM(f.Profit) AS TotalProfit
    FROM Fact_Sales AS f
    INNER JOIN Dim_Product AS p ON f.ProductKey = p.ProductKey
    INNER JOIN Dim_Location AS l ON f.LocationKey = l.LocationKey
    GROUP BY l.Region, p.Category
),
ProblemRegionCategory AS (
    SELECT TOP (1) Region, Category
    FROM RegionCategoryProfit
    ORDER BY TotalProfit ASC
),
ProductProfit AS (
    SELECT l.Region, p.Category, p.ProductName, SUM(f.Profit) AS TotalProfit
    FROM Fact_Sales AS f
    INNER JOIN Dim_Product AS p ON f.ProductKey = p.ProductKey
    INNER JOIN Dim_Location AS l ON f.LocationKey = l.LocationKey
    INNER JOIN ProblemRegionCategory AS prc
        ON prc.Region = l.Region AND prc.Category = p.Category
    GROUP BY l.Region, p.Category, p.ProductName
),
ProblemProduct AS (
    SELECT TOP (1) Region, Category, ProductName
    FROM ProductProfit
    ORDER BY TotalProfit ASC
)
SELECT
    f.OrderID, d.FullDate, p.ProductName, l.Region, l.State, l.City,
    f.Sales, f.Profit, f.Quantity, f.Discount
FROM Fact_Sales AS f
INNER JOIN Dim_Date AS d ON f.OrderDateKey = d.DateKey
INNER JOIN Dim_Product AS p ON f.ProductKey = p.ProductKey
INNER JOIN Dim_Location AS l ON f.LocationKey = l.LocationKey
INNER JOIN ProblemProduct AS pp
    ON pp.Region = l.Region
   AND pp.Category = p.Category
   AND pp.ProductName = p.ProductName
ORDER BY f.Profit ASC, d.FullDate;
GO

-- 5. PIVOT
-- Region is used as a geographical proxy because Branch is not a separate
-- attribute in the source dataset.

SELECT
    l.Region,
    SUM(CASE WHEN p.Category = 'Furniture' THEN f.Sales ELSE 0 END) AS Furniture,
    SUM(CASE WHEN p.Category = 'Office Supplies' THEN f.Sales ELSE 0 END) AS Office_Supplies,
    SUM(CASE WHEN p.Category = 'Technology' THEN f.Sales ELSE 0 END) AS Technology
FROM Fact_Sales AS f
INNER JOIN Dim_Location AS l ON f.LocationKey = l.LocationKey
INNER JOIN Dim_Product AS p ON f.ProductKey = p.ProductKey
GROUP BY l.Region
ORDER BY l.Region;
GO

-- 6. AGGREGATION TABLE
-- Region is stored under the agreed Branch alias; it is not a true branch.

IF OBJECT_ID('dbo.agg_sales_month_branch_category', 'U') IS NULL
BEGIN
    CREATE TABLE dbo.agg_sales_month_branch_category (
        YearNumber INT NOT NULL,
        MonthNumber INT NOT NULL,
        MonthName NVARCHAR(20) NOT NULL,
        Branch NVARCHAR(50) NOT NULL,
        Category NVARCHAR(50) NOT NULL,
        TotalSales DECIMAL(18, 4) NOT NULL,
        TotalProfit DECIMAL(18, 4) NOT NULL,
        TotalOrders INT NOT NULL
    );
END;
GO

TRUNCATE TABLE dbo.agg_sales_month_branch_category;
GO

INSERT INTO dbo.agg_sales_month_branch_category (
    YearNumber, MonthNumber, MonthName, Branch, Category,
    TotalSales, TotalProfit, TotalOrders
)
SELECT
    d.YearNumber, d.MonthNumber, d.MonthName,
    l.Region AS Branch, p.Category,
    SUM(f.Sales), SUM(f.Profit), COUNT(DISTINCT f.OrderID)
FROM Fact_Sales AS f
INNER JOIN Dim_Date AS d ON f.OrderDateKey = d.DateKey
INNER JOIN Dim_Location AS l ON f.LocationKey = l.LocationKey
INNER JOIN Dim_Product AS p ON f.ProductKey = p.ProductKey
GROUP BY d.YearNumber, d.MonthNumber, d.MonthName, l.Region, p.Category;
GO

SELECT
    COUNT(*) AS AggregationRows,
    SUM(TotalSales) AS TotalSales,
    SUM(TotalProfit) AS TotalProfit
FROM dbo.agg_sales_month_branch_category;
GO

-- 7. SELECTED OLAP ARCHITECTURE: HOLAP
-- Summary layer: dbo.agg_sales_month_branch_category stores pre-aggregated
-- monthly measures by year, month, geographical region, and category.
-- Detail layer: Fact_Sales joined to dimensions supports Drill-Down analysis.
-- Together, the summary and detail layers implement a HOLAP approach.
