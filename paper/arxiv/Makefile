# Build the paper locally and make the arXiv upload.
#   make          tamil snippets + tlp1.pdf
#   make arxiv    tlp1-arxiv.tar.gz (tex, bbl, tamil/*.pdf)
all: tlp1.pdf

tamil: tlp1.tex build_tamil.py
	python3 build_tamil.py

tlp1.pdf: tlp1.tex refs.bib tamil
	pdflatex -interaction=nonstopmode tlp1 >/dev/null
	bibtex tlp1 >/dev/null
	pdflatex -interaction=nonstopmode tlp1 >/dev/null
	pdflatex -interaction=nonstopmode -halt-on-error tlp1 | grep -E "Warning|Error|Output" || true

arxiv: tlp1.pdf
	tar czf tlp1-arxiv.tar.gz tlp1.tex tlp1.bbl tamil/*.pdf

clean:
	rm -f tlp1.aux tlp1.log tlp1.out tlp1.blg tlp1.bbl tlp1.pdf tlp1-arxiv.tar.gz

.PHONY: all tamil arxiv clean
