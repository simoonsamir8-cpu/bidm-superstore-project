-- Checks to run after loading. Expected values are in the comments.
USE SuperstoreDW;
GO
-- 9994 lines, 5009 orders, 793 customers, 2297200.86 sales, 286397.02 profit, 37873 units, 1871 loss lines
SELECT COUNT(*) AS OrderLines,
       COUNT(DISTINCT OrderID) AS Orders,
       COUNT(DISTINCT CustomerKey) AS Customers,
       SUM(Sales) AS TotalSales,
       SUM(Profit) AS TotalProfit,
       SUM(Quantity) AS UnitsSold,
       SUM(CASE WHEN Profit < 0 THEN 1 ELSE 0 END) AS LossLines
FROM Fact_Sales;

-- Furniture ~2.49, Office Supplies ~17.04, Technology ~17.40
SELECT p.Category, SUM(f.Profit) * 100.0 / SUM(f.Sales) AS ProfitMarginPct
FROM Fact_Sales f JOIN Dim_Product p ON p.ProductKey = f.ProductKey
GROUP BY p.Category
ORDER BY p.Category;

-- Must also be 9994 (no rows lost or multiplied by the joins)
SELECT COUNT(*) AS ViewRows FROM vw_SalesAnalysis;
