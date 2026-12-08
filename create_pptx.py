#!/usr/bin/env python3
from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
import os

# Create presentation
prs = Presentation()

def add_title_slide(title, subtitle=""):
    slide_layout = prs.slide_layouts[0]
    slide = prs.slides.add_slide(slide_layout)
    title_placeholder = slide.shapes.title
    title_placeholder.text = title
    title_tf = title_placeholder.text_frame
    for paragraph in title_tf.paragraphs:
        for run in paragraph.runs:
            run.font.name = 'Calibri'
            run.font.size = Pt(44)
            run.font.bold = True
            run.font.color.rgb = RGBColor(26, 115, 232)
    
    if subtitle:
        subtitle_placeholder = slide.placeholders[1]
        subtitle_placeholder.text = subtitle
        subtitle_tf = subtitle_placeholder.text_frame
        for paragraph in subtitle_tf.paragraphs:
            for run in paragraph.runs:
                run.font.name = 'Calibri'
                run.font.size = Pt(24)
                run.font.color.rgb = RGBColor(80, 80, 80)

def add_content_slide(title, content, sql_query=None):
    slide_layout = prs.slide_layouts[1]
    slide = prs.slides.add_slide(slide_layout)
    
    title_placeholder = slide.shapes.title
    title_placeholder.text = title
    title_tf = title_placeholder.text_frame
    for paragraph in title_tf.paragraphs:
        for run in paragraph.runs:
            run.font.name = 'Calibri'
            run.font.size = Pt(32)
            run.font.bold = True
            run.font.color.rgb = RGBColor(31, 41, 55)
    
    body = slide.shapes.placeholders[1]
    tf = body.text_frame
    tf.clear()
    
    lines = content.split('\n')
    for i, line in enumerate(lines):
        if line.strip():
            p = tf.add_paragraph()
            p.text = line.strip()
            p.level = 0 if i < 8 else 1
            p.font.name = 'Calibri'
            p.font.size = Pt(20)
            p.font.color.rgb = RGBColor(55, 63, 70)
            if i == 0:
                p.font.bold = True
    
    if sql_query:
        left = Inches(0.5)
        top = Inches(3.5)
        width = Inches(9)
        height = Inches(2)
        txBox = slide.shapes.add_textbox(left, top, width, height)
        txf = txBox.text_frame
        txf.word_wrap = True
        
        p = txf.paragraphs[0]
        p.text = sql_query
        p.font.name = 'JetBrains Mono'
        p.font.size = Pt(14)
        p.font.color.rgb = RGBColor(31, 41, 55)
        
        shape = slide.shapes[slide.shapes.count - 1]
        shape.line.fill.background()
        shape.fill.solid()
        shape.fill.fore_color.rgb = RGBColor(248, 250, 252)
        shape.line.color.rgb = RGBColor(229, 231, 235)

# Create slides
add_title_slide("SQL Subqueries: Mastering Nested Queries", "A comprehensive guide to thinking through problems and solving them with SQL subqueries\n\nPresentation by Parth Chawla")

add_content_slide("What is a Subquery?", """A subquery is a SELECT statement nested inside another SQL statement.

Also called: inner query, nested query, or sub-SELECT

The inner query is executed first, then the outer query uses its results

Think of it as solving a puzzle: solve the inner puzzle first, then use those pieces to complete the outer puzzle""")

add_content_slide("The Thinking Process", """Think of it as solving a puzzle: solve the inner puzzle first, then use those pieces to complete the outer puzzle.

5-Step Problem-Solving Framework:

IDENTIFY: What data do you need? What's the final output?
ANALYZE: Do you need aggregated data (AVG, MAX, COUNT)?
PLAN: What should the inner query return?
BUILD: Write the inner query first
WRAP: Use the inner query results in the outer query

Example: "Find employees earning above average salary"
Thought Process: "First, calculate the average salary (inner query), then filter employees earning more (outer query)"""")

add_content_slide("Types of Subqueries", """Four Main Types:

SCALAR SUBQUERY (Returns single value)
TABLE SUBQUERY (Returns multiple rows/columns)
ROW SUBQUERY (Returns single row)
CORRELATED SUBQUERY (Depends on outer query)""")

add_content_slide("Problem 1: Employees Above Average", """Find all employees earning more than the average salary

Key concepts:
- Inner query: (SELECT AVG(salary) FROM employees) calculates average
- Outer query: Filters employees earning more than average
- Result: List of high earners with their salaries""", 
"SELECT name, salary FROM employees WHERE salary > (SELECT AVG(salary) FROM employees);")

add_content_slide("Problem 2: Customers with Recent Orders", """List customers who placed an order in the last 30 days

Key concepts:
- Inner query: Finds customer IDs with recent orders
- Outer query: Gets customer names for those IDs
- Uses IN operator to match multiple values""",
"SELECT name FROM customers WHERE id IN (SELECT customer_id FROM orders WHERE order_date > NOW() - INTERVAL 30 DAY);")

add_content_slide("Problem 3: Employees in Same Department", """Find all employees in the same department as John

Key concepts:
- Inner query: Gets John's department ID
- Outer query: Finds all others in same department
- Uses != to exclude John himself""",
"SELECT name, department_id FROM employees WHERE department_id = (SELECT department_id FROM employees WHERE name = 'John') AND name != 'John';")

add_content_slide("Problem 4: Orders with Maximum Amount", """Find orders with the highest total amount

Key concepts:
- Inner query: Finds the highest order total
- Outer query: Returns all orders with that amount
- Returns multiple orders if tied for maximum""",
"SELECT order_id, total_amount, order_date FROM orders WHERE total_amount = (SELECT MAX(total_amount) FROM orders);")

add_content_slide("Problem 5: Products Never Ordered", """Find products that have never been ordered

WARNING: Handle NULLs carefully with NOT IN

Key concepts:
- Inner query: Gets all ordered product IDs
- Outer query: Finds products NOT in that list
- Uses NOT IN for exclusion""",
"SELECT name, category FROM products WHERE id NOT IN (SELECT product_id FROM order_items WHERE quantity > 0);")

add_content_slide("Best Practices & Performance", """Use subqueries when you need aggregated data, checking existence, simplifying complex queries, or filtering based on calculated values

Avoid subqueries for simple joins, critical performance needs, multiple table joins, or repeated data access

Performance Tips:
- Index columns used in subquery conditions
- Use EXISTS instead of IN for large datasets
- Limit subqueries to necessary scope
- Consider JOINs when performance is critical
- Use aliases to make correlated subqueries readable
- Test with EXPLAIN to see execution plan""")

add_content_slide("Common Pitfalls", """Multiple Rows Error: Subquery returns more than one value
Fix: Ensure single value or use IN

NULL Handling: NOT IN with NULLs returns nothing
Fix: Use NOT EXISTS or add 'AND column IS NOT NULL' condition

Ambiguous Columns: Column name confusion in joins
Fix: Always qualify with table aliases (e1.salary vs e2.salary)""")

add_content_slide("EXISTS vs IN", """EXISTS:
- Returns TRUE/FALSE as soon as match found
- Better for existence checks
- Handles NULLs naturally
- Stops searching after first match

IN:
- Compares against a list of values
- Evaluates entire subquery first
- Slower for large datasets
- More readable for simple conditions

Recommendation: Use EXISTS for large datasets, IN for small result sets""")

add_content_slide("Real-World Use Cases", """E-commerce: Find customers who haven't purchased in 90 days
HR: Identify employees eligible for promotion (above department average)
Finance: Detect transactions exceeding daily average
Marketing: Find products with below-average sales

Example (E-commerce):
SELECT name FROM customers WHERE id NOT IN (SELECT DISTINCT customer_id FROM orders WHERE order_date > NOW() - INTERVAL 90 DAY)
This helps identify customers for re-engagement campaigns""")

add_content_slide("Key Takeaways", """1. Subqueries solve problems incrementally - think step by step
2. Three main types: Scalar, Row, Table subqueries
3. Correlated subqueries have performance implications
4. Use EXISTS for existence checks, IN for membership tests
5. Always consider alternatives like JOINs and window functions
6. Test with real data and EXPLAIN to optimize
7. Handle NULL values carefully, especially with NOT IN

Remember: The key is to think incrementally - solve the inner puzzle first, then use those pieces to complete the outer puzzle!""")

# Save
output_path = 'static/sql-subqueries-presentation/SQL_Subqueries_Presentation.pptx'
prs.save(output_path)
print(f"PPTX file created: {output_path}")
print(f"File size: {os.path.getsize(output_path) / 1024:.1f} KB")