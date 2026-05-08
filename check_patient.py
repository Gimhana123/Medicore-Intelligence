from core.database import execute_query
query = "SELECT * FROM patients WHERE first_name ILIKE '%Hasitha%' OR last_name ILIKE '%Samarasinghe%'"
results = execute_query(query)
print(results)
