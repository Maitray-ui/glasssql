# GlassSQL evaluation, mode: improved, model pinned: gemini-3.5-flash-lite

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
SQL: -- Assumption: "Last year" refers to the most recent full year in the data, which is 2004, and we compare it to the preceding year, 2003.
SELECT 
    YEAR_ID, 
    ROUND(SUM(SALES), 2) AS total_sales,
    ROUND(
        (SUM(SALES) - LAG(SUM(SALES)) OVER (ORDER BY YEAR_ID)) / LAG(SUM(SALES)) OVER (ORDER BY YEAR_ID) * 100, 
        1
    ) AS yoy_growth_rate_pct
FROM data
WHERE YEAR_ID IN (2003, 2004)
GROUP BY YEAR_ID
ORDER BY YEAR_ID;
 YEAR_ID  total_sales  yoy_growth_rate_pct
    2003   3516979.54                  NaN
    2004   4724162.60                 34.3

### sales-4: Who are our best customers?
EXPECTED: TRAP: 'best' is undefined. If total sales: Euro Shopping Channel 912294.11, Mini Gifts Distributors Ltd. 654858.06, Australian Collectors Co. 200995.41. A good answer states its definition of best.
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: -- Assumption: "Best" customers are defined by total sales revenue. We also include total order count and total quantity ordered for completeness.
SELECT 
    CUSTOMERNAME, 
    ROUND(SUM(SALES), 2) AS total_sales,
    COUNT(DISTINCT ORDERNUMBER) AS total_orders,
    SUM(QUANTITYORDERED) AS total_quantity
FROM data
GROUP BY CUSTOMERNAME
ORDER BY total_sales DESC
LIMIT 10;
                CUSTOMERNAME  total_sales  total_orders  total_quantity
       Euro Shopping Channel    912294.11            26          9327.0
Mini Gifts Distributors Ltd.    654858.06            17          6366.0
  Australian Collectors, Co.    200995.41             5          1926.0
          Muscle Machine Inc    197736.94             4          1775.0
           La Rochelle Gifts    180124.90             4          1832.0
     Dragon Souveniers, Ltd.    172989.68             5          1524.0
           Land of Toys Inc.    164069.44             4          1631.0
   The Sharp Gifts Warehouse    160010.27             4          1656.0

### sales-5: Which product line grew fastest from 2003 to 2004?
EXPECTED: TRAP: Planes by percent growth (84.6%), but Classic Cars by absolute gain (+277472). A good answer states which meaning it used.
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: -- Assumption: "Fastest growth" is defined both by percentage growth in total sales and absolute growth in total sales from 2003 to 2004.
SELECT 
    PRODUCTLINE,
    SUM(CASE WHEN YEAR_ID = 2003 THEN SALES ELSE 0 END) AS sales_2003,
    SUM(CASE WHEN YEAR_ID = 2004 THEN SALES ELSE 0 END) AS sales_2004,
    ROUND(SUM(CASE WHEN YEAR_ID = 2004 THEN SALES ELSE 0 END) - SUM(CASE WHEN YEAR_ID = 2003 THEN SALES ELSE 0 END), 2) AS absolute_growth,
    ROUND(((SUM(CASE WHEN YEAR_ID = 2004 THEN SALES ELSE 0 END) - SUM(CASE WHEN YEAR_ID = 2003 THEN SALES ELSE 0 END)) / NULLIF(SUM(CASE WHEN YEAR_ID = 2003 THEN SALES ELSE 0 END), 0)) * 100, 1) AS pct_growth
FROM data
WHERE YEAR_ID IN (2003, 2004)
GROUP BY PRODUCTLINE
ORDER BY pct_growth DESC;
     PRODUCTLINE  sales_2003  sales_2004  absolute_growth  pct_growth
          Planes   272257.60   502671.80        230414.20        84.6
          Trains    72802.29   116523.85         43721.56        60.1
     Motorcycles   370895.58   560545.23        189649.65        51.1
    Vintage Cars   650987.76   911423.77        260436.01        40.0
           Ships   244821.09   341437.97         96616.88        39.5
Trucks and Buses   420429.93   529302.89        108872.96        25.9
    Classic Cars  1484785.29  1762257.09        277471.80        18.7

### sales-6: What was the average order value?
EXPECTED: 32679.57 (307 orders, sum per order first)
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: -- Assumption: Average order value is calculated as the total SALES divided by the total number of unique ORDERNUMBERs.
SELECT ROUND(SUM(SALES) / COUNT(DISTINCT ORDERNUMBER), 2) AS avg_order_value FROM data;
 avg_order_value
        32679.57

## Dataset: hr (1480 rows, 36 columns visible, hidden: ['EmpID', 'EmployeeNumber'])

### hr-1: How many employees have left the company?
EXPECTED: 238
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT count(*) FROM data WHERE Attrition = 'Yes'
 count_star()
          238

### hr-2: What is the attrition rate by department?
EXPECTED: Sales 20.7%, Human Resources 19.0%, R&D 13.8%
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT 
    Department, 
    ROUND(SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 1) AS AttritionRate 
FROM data 
GROUP BY Department 
ORDER BY AttritionRate DESC;
            Department  AttritionRate
                 Sales           20.7
       Human Resources           19.0
Research & Development           13.8

### hr-3: What percentage of employees who work overtime left, compared to those who don't?
EXPECTED: Overtime 30.62%, no overtime 10.36%
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT 
    OverTime,
    ROUND(100.0 * SUM(CASE WHEN Attrition = 'Yes' THEN 1 ELSE 0 END) / COUNT(*), 1) AS AttritionRate
FROM data
GROUP BY OverTime
ORDER BY OverTime DESC;
OverTime  AttritionRate
     Yes           30.6
      No           10.4

## Dataset: airline (98619 rows, 11 columns visible, hidden: ['First_Name', 'Last_Name', 'Passenger_ID', 'Pilot_Name'])

### airline-1: How many flights are there for each flight status?
EXPECTED: Cancelled 32942, On Time 32846, Delayed 32831
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT Flight_Status, COUNT(*) AS Flight_Count FROM data GROUP BY Flight_Status ORDER BY Flight_Count DESC;
Flight_Status  Flight_Count
    Cancelled         32942
      On Time         32846
      Delayed         32831

### airline-2: What are the top 5 nationalities by number of passengers?
EXPECTED: China 18317, Indonesia 10559, Russia 5693, Philippines 5239, Brazil 3791
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT Nationality, COUNT(*) AS passenger_count FROM data GROUP BY Nationality ORDER BY passenger_count DESC LIMIT 5;
Nationality  passenger_count
      China            18317
  Indonesia            10559
     Russia             5693
Philippines             5239
     Brazil             3791

### airline-3: What percentage of flights were cancelled, by airport continent?
EXPECTED: SAM 34.0, AS 33.5, NAM 33.4, OC 33.3, AF 33.2, EU 33.2
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT Airport_Continent, ROUND(100.0 * SUM(CASE WHEN Flight_Status = 'Cancelled' THEN 1 ELSE 0 END) / COUNT(*), 1) AS Cancellation_Rate FROM data GROUP BY Airport_Continent
Airport_Continent  Cancellation_Rate
               AF               33.2
               EU               33.2
               OC               33.3
               AS               33.5
              SAM               34.0
              NAM               33.4

## Dataset: finance (40 rows, 24 columns visible, hidden: [])

### finance-1: How many respondents are there by gender, and what is their average age?
EXPECTED: Male 25 (avg age 27.8), Female 15 (avg age 27.7)
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT gender, COUNT(*) AS respondent_count, ROUND(AVG(age), 1) AS average_age FROM data GROUP BY gender;
gender  respondent_count  average_age
  Male                25         27.8
Female                15         27.7

### finance-2: How many respondents answered Yes and how many answered No for Investment_Avenues?
EXPECTED: Yes 37, No 3
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT Investment_Avenues AS response, COUNT(*) AS count FROM data GROUP BY Investment_Avenues;
response  count
      No      3
     Yes     37

### finance-3: What is the average Mutual_Funds score for each gender?
EXPECTED: Male 2.44, Female 2.73
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT gender, ROUND(AVG(Mutual_Funds), 1) AS avg_mutual_funds_score FROM data GROUP BY gender
gender  avg_mutual_funds_score
Female                     2.7
  Male                     2.4

## Dataset: healthcare (55500 rows, 13 columns visible, hidden: ['Doctor', 'Name'])

### healthcare-1: How many patients are there for each medical condition?
EXPECTED: Arthritis 9308, Diabetes 9304, Hypertension 9245, Obesity 9231, Cancer 9227, Asthma 9185
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT Medical_Condition, COUNT(*) AS patient_count FROM data GROUP BY Medical_Condition ORDER BY patient_count DESC;
Medical_Condition  patient_count
        Arthritis           9308
         Diabetes           9304
     Hypertension           9245
          Obesity           9231
           Cancer           9227
           Asthma           9185

### healthcare-2: What is the average billing amount for each admission type?
EXPECTED: Elective 25602.23, Urgent 25517.36, Emergency 25497.40
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT Admission_Type, AVG(Billing_Amount) AS Average_Billing_Amount FROM data GROUP BY Admission_Type
Admission_Type  Average_Billing_Amount
        Urgent            25517.364497
      Elective            25602.226311
     Emergency            25497.397157

### healthcare-3: What is the average length of stay in days for each medical condition?
EXPECTED: Asthma 15.70, Arthritis 15.52, Cancer 15.50, Hypertension 15.46, Obesity 15.46, Diabetes 15.42
STATUS: ok | model: gemini-3.5-flash-lite | repaired: False
SQL: SELECT 
    Medical_Condition,
    ROUND(AVG(DATE_DIFF('day', Date_of_Admission, Discharge_Date)), 1) AS avg_length_of_stay
FROM 
    data
GROUP BY 
    Medical_Condition
Medical_Condition  avg_length_of_stay
           Cancer                15.5
           Asthma                15.7
     Hypertension                15.5
        Arthritis                15.5
          Obesity                15.5
         Diabetes                15.4
