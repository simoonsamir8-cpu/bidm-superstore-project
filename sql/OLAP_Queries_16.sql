USE SuperstoreDW;
GO

-- Supporting validation only: check row counts in the fact and dimension tables.
-- The five required OLAP operations are implemented in ../OLAP_Operations.sql.

SELECT 'Dim_Date' AS TableName, COUNT(*) AS TotalRows FROM dbo.Dim_Date
UNION ALL
SELECT 'Dim_Customer', COUNT(*) FROM dbo.Dim_Customer
UNION ALL
SELECT 'Dim_Product', COUNT(*) FROM dbo.Dim_Product
UNION ALL
SELECT 'Dim_Location', COUNT(*) FROM dbo.Dim_Location
UNION ALL
SELECT 'Dim_ShipMode', COUNT(*) FROM dbo.Dim_ShipMode
UNION ALL
SELECT 'Fact_Sales', COUNT(*) FROM dbo.Fact_Sales;
GO
