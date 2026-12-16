.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara930 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara930 demo

grafico:
	./bin/ara930 grafico assets/grafico.svg

serve:
	./bin/ara930 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara930 grafico /tmp/ara930-grafico-check.svg
	diff assets/grafico.svg /tmp/ara930-grafico-check.svg
	./bin/ara930 demo > /dev/null
	./bin/ara930 avaliar exemplo/politica.json > /dev/null

clean:
	find . -name __pycache__ -type d -exec rm -rf {} +
