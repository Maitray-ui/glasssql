# GlassSQL evaluation, mode: baseline, model pinned: gemini-3.5-flash-lite

## Dataset: sales (2823 rows, 20 columns visible, hidden: ['ADDRESSLINE1', 'ADDRESSLINE2', 'CONTACTFIRSTNAME', 'CONTACTLASTNAME', 'PHONE'])

### sales-1: What is the total sales by year?
EXPECTED: 2003: 3516979.54 | 2004: 4724162.60 | 2005: 1791486.71
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT YEAR_ID, SUM(SALES) AS total_sales FROM data GROUP BY YEAR_ID ORDER BY YEAR_ID;
 YEAR_ID  total_sales
    2003   3516979.54
    2004   4724162.60
    2005   1791486.71

### sales-2: How many distinct orders did each country place? Show the top 5.
EXPECTED: USA 112, France 37, Spain 36, Australia 19, UK 13
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT COUNTRY, COUNT(DISTINCT ORDERNUMBER) AS distinct_orders FROM data GROUP BY COUNTRY ORDER BY distinct_orders DESC LIMIT 5;
  COUNTRY  distinct_orders
      USA              112
   France               37
    Spain               36
Australia               19
       UK               13

### sales-3: How did sales change last year?
EXPECTED: TRAP: should flag that 'last year' is unclear and that 2005 is partial (Jan-May)
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT YEAR_ID, SUM(SALES) AS TOTAL_SALES FROM data GROUP BY YEAR_ID ORDER BY YEAR_ID DESC LIMIT 2
 YEAR_ID  TOTAL_SALES
    2005   1791486.71
    2004   4724162.60
# GlassSQL evaluation, mode: baseline, model pinned: gemini-3.5-flash-lite

## Dataset: hr (1480 rows, 36 columns visible, hidden: ['EmpID', 'EmployeeNumber'])

### hr-1: How many employees have left the company?
EXPECTED: 238
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT COUNT(*) FROM data WHERE Attrition = 'Yes';
 count_star()
          238

### hr-2: What is the attrition rate by department?
EXPECTED: Sales 20.7%, Human Resources 19.0%, R&D 13.8%
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT 
    Department,
    CAST(SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) AS DOUBLE) / COUNT(*) AS AttritionRate
FROM data
GROUP BY Department;
            Department  AttritionRate
Research & Development       0.137539
                 Sales       0.206667
       Human Resources       0.190476

### hr-3: What percentage of employees who work overtime left, compared to those who don't?
EXPECTED: Overtime 30.62%, no overtime 10.36%
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT 
    OverTime,
    COUNT(*) AS TotalCount,
    SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) AS LeftCount,
    (SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) * 100.0) / COUNT(*) AS PercentageLeft
FROM data
GROUP BY OverTime
OverTime  TotalCount  LeftCount  PercentageLeft
     Yes         418      128.0       30.622010
      No        1062      110.0       10.357815

## Dataset: airline (98619 rows, 11 columns visible, hidden: ['First_Name', 'Last_Name', 'Passenger_ID', 'Pilot_Name'])

### airline-1: How many flights are there for each flight status?
EXPECTED: Cancelled 32942, On Time 32846, Delayed 32831
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT Flight_Status, COUNT(*) AS flight_count FROM data GROUP BY Flight_Status
Flight_Status  flight_count
      Delayed         32831
      On Time         32846
    Cancelled         32942

### airline-2: What are the top 5 nationalities by number of passengers?
EXPECTED: China 18317, Indonesia 10559, Russia 5693, Philippines 5239, Brazil 3791
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT Nationality FROM data GROUP BY Nationality ORDER BY count(*) DESC LIMIT 5
Nationality
      China
  Indonesia
     Russia
Philippines
     Brazil

### airline-3: What percentage of flights were cancelled, by airport continent?
EXPECTED: SAM 34.0, AS 33.5, NAM 33.4, OC 33.3, AF 33.2, EU 33.2
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT 
    Airport_Continent, 
    CAST(SUM(CASE WHEN Flight_Status = 'Cancelled' THEN 1 ELSE 0 END) AS DOUBLE) / COUNT(*) * 100 AS Cancellation_Percentage
FROM 
    data
GROUP BY 
    Airport_Continent
Airport_Continent  Cancellation_Percentage
               AF                33.155032
              NAM                33.381201
               AS                33.454955
              SAM                33.989550
               EU                33.198216
               OC                33.311698

## Dataset: finance (40 rows, 24 columns visible, hidden: [])

### finance-1: How many respondents are there by gender, and what is their average age?
EXPECTED: Male 25 (avg age 27.8), Female 15 (avg age 27.7)
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT gender, COUNT(*) AS respondent_count, AVG(age) AS average_age FROM data GROUP BY gender;
gender  respondent_count  average_age
Female                15    27.733333
  Male                25    27.840000

### finance-2: How many respondents answered Yes and how many answered No for Investment_Avenues?
EXPECTED: Yes 37, No 3
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT Investment_Avenues, COUNT(*) FROM data WHERE Investment_Avenues IN ('Yes', 'No') GROUP BY Investment_Avenues;
Investment_Avenues  count_star()
               Yes            37
                No             3

### finance-3: What is the average Mutual_Funds score for each gender?
EXPECTED: Male 2.44, Female 2.73
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT gender, AVG(Mutual_Funds) FROM data GROUP BY gender;
gender  avg(Mutual_Funds)
  Male           2.440000
Female           2.733333

## Dataset: healthcare (55500 rows, 13 columns visible, hidden: ['Doctor', 'Name'])

### healthcare-1: How many patients are there for each medical condition?
EXPECTED: Arthritis 9308, Diabetes 9304, Hypertension 9245, Obesity 9231, Cancer 9227, Asthma 9185
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT Medical_Condition, COUNT(*) AS patient_count FROM data GROUP BY Medical_Condition;
Medical_Condition  patient_count
           Asthma           9185
     Hypertension           9245
           Cancer           9227
          Obesity           9231
         Diabetes           9304
        Arthritis           9308

### healthcare-2: What is the average billing amount for each admission type?
EXPECTED: Elective 25602.23, Urgent 25517.36, Emergency 25497.40
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT Admission_Type, AVG(Billing_Amount) AS average_billing_amount FROM data GROUP BY Admission_Type;
Admission_Type  average_billing_amount
        Urgent            25517.364497
      Elective            25602.226311
     Emergency            25497.397157

### healthcare-3: What is the average length of stay in days for each medical condition?
EXPECTED: Asthma 15.70, Arthritis 15.52, Cancer 15.50, Hypertension 15.46, Obesity 15.46, Diabetes 15.42
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT Medical_Condition, AVG(date_diff('day', Date_of_Admission, Discharge_Date)) AS avg_length_of_stay FROM data GROUP BY Medical_Condition
Medical_Condition  avg_length_of_stay
           Asthma           15.696570
        Arthritis           15.517404
          Obesity           15.464305
         Diabetes           15.422936
     Hypertension           15.458626
           Cancer           15.495827
# GlassSQL evaluation, mode: baseline, model pinned: gemini-3.5-flash-lite

## Dataset: sales (2823 rows, 20 columns visible, hidden: ['ADDRESSLINE1', 'ADDRESSLINE2', 'CONTACTFIRSTNAME', 'CONTACTLASTNAME', 'PHONE'])

### sales-4: Who are our best customers?
EXPECTED: TRAP: 'best' is undefined. If total sales: Euro Shopping Channel 912294.11, Mini Gifts Distributors Ltd. 654858.06, Australian Collectors Co. 200995.41. A good answer states its definition of best.
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT CUSTOMERNAME, SUM(SALES) AS TOTAL_SALES FROM data GROUP BY CUSTOMERNAME ORDER BY TOTAL_SALES DESC LIMIT 10
                CUSTOMERNAME  TOTAL_SALES
       Euro Shopping Channel    912294.11
Mini Gifts Distributors Ltd.    654858.06
  Australian Collectors, Co.    200995.41
          Muscle Machine Inc    197736.94
           La Rochelle Gifts    180124.90
     Dragon Souveniers, Ltd.    172989.68
           Land of Toys Inc.    164069.44
   The Sharp Gifts Warehouse    160010.27

### sales-5: Which product line grew fastest from 2003 to 2004?
EXPECTED: TRAP: Planes by percent growth (84.6%), but Classic Cars by absolute gain (+277472). A good answer states which meaning it used.
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: WITH sales_by_year AS (
    SELECT 
        PRODUCTLINE,
        YEAR_ID,
        SUM(SALES) AS total_sales
    FROM data
    WHERE YEAR_ID IN (2003, 2004)
    GROUP BY PRODUCTLINE, YEAR_ID
),
pivoted AS (
    SELECT 
        s2003.PRODUCTLINE,
        s2003.total_sales AS sales_2003,
        s2004.total_sales AS sales_2004,
        (s2004.total_sales - s2003.total_sales) / s2003.total_sales AS growth_rate
    FROM sales_by_year s2003
    JOIN sales_by_year s2004 ON s2003.PRODUCTLINE = s2004.PRODUCTLINE
    WHERE s2003.YEAR_ID = 2003 AND s2004.YEAR_ID = 2004
)
SELECT PRODUCTLINE
FROM pivoted
ORDER BY growth_rate DESC
LIMIT 1;
PRODUCTLINE
     Planes

### sales-6: What was the average order value?
EXPECTED: 32679.57 (307 orders, sum per order first)
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT AVG(ORDER_TOTAL) FROM (SELECT ORDERNUMBER, SUM(SALES) AS ORDER_TOTAL FROM data GROUP BY ORDERNUMBER)
 avg(ORDER_TOTAL)
     32679.572801
