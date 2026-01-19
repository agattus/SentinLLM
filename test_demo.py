from sentinllm import Sentinel

# We tell it to look for People and Companies
guard = Sentinel(entities=["PERSON", "ORG"])

prompt = """
I used to work at Google with Arun Kumar in New York City. 
And my phone is 123-456-7890 and email is xyz@company.com
 My SSN is 123-45-6789 and my credit card number is 1234-5678-9012-3456.
"""
print("Original:", prompt)

safe, key = guard.sanitize(prompt)

print("Sanitized:", safe)
print("Key:", key)