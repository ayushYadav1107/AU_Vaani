import os

os.environ["LLM_PROVIDER"] = ""  # a key in .env must not make the tests spend requests or change results
os.environ["DATA_SOURCE"] = "synthetic"  # the tests know these customers by heart
