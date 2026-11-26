.PHONY: contract

contract: ## Compare frontend API usage and enum constants with the live backend OpenAPI
	node scripts/check-contract.mjs
