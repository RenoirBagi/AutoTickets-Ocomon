import importlib.util
import sys

dependencies = [
    ('pandas', '2.2.3'),
    ('playwright', '1.58.0'),
    ('openpyxl', '3.1.5'),
    ('dotenv', 'python-dotenv') # python-dotenv is imported as dotenv
]

print(f"Python Version: {sys.version}")
print("-" * 30)

for module_name, package_name in dependencies:
    spec = importlib.util.find_spec(module_name)
    if spec is None:
        print(f"[MISSING] {package_name}")
    else:
        try:
            module = importlib.import_module(module_name)
            version = getattr(module, '__version__', 'unknown')
            print(f"[INSTALLED] {package_name} (Version: {version})")
        except ImportError:
             print(f"[MISSING] {package_name}")
