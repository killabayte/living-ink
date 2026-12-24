.PHONY: help publish-site

help:
	@echo "Run make publish-site to publish site/ from origin/main to gh-pages."

# GitHub Pages serves the branch gh-pages. It gets the folder site/ of the merged main.
publish-site:
	git fetch origin main
	commit=$$(git commit-tree -m "The site of $$(git rev-parse --short FETCH_HEAD)" FETCH_HEAD:site) && \
	git push --force origin "$$commit:refs/heads/gh-pages"
