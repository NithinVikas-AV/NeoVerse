import os
import subprocess

# Test vulnerable code
test_code = '''
import os
def sql_injection(user_input):
    query = f"SELECT * FROM users WHERE name = '{user_input}'"
    return query

def command_injection(cmd):
    os.system(cmd)
'''

# Test the semgrep scanner
import sys
sys.path.append('d:/Hackathons/cognivara5/backend')

from app.utils.semgrep_scanner import SemgrepScanner
import asyncio

async def test_semgrep():
    result = await SemgrepScanner.scan(test_code)
    print(f"Score: {result.score}")
    print(f"Total findings: {result.total_findings}")
    print(f"Error: {result.error}")
    if result.findings:
        print("Findings:")
        for finding in result.findings[:5]:
            print(f"  - {finding['severity']}: {finding['message']}")

if __name__ == "__main__":
    asyncio.run(test_semgrep())
