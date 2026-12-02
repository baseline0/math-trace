        let currentFormulas = [];
        let currentIndex = 0;

        async function fetchPaper() {
            const url = document.getElementById('arxiv-url').value.trim();
            if (!url) {
                showMessage('Please enter an arXiv URL', 'error');
                return;
            }

            document.getElementById('fetch-btn').disabled = true;
            showMessage('Extracting formulas...', 'loading');

            try {
                // Fetch paper and extract formulas
                const fetchResp = await fetch('/api/fetch-paper?url=' + encodeURIComponent(url), {
                    method: 'POST'
                });
                if (!fetchResp.ok) {
                    const err = await fetchResp.json();
                    throw new Error(err.detail || 'Failed to fetch paper');
                }
                const fetchData = await fetchResp.json();
                const paperId = fetchData.paper_id;
                document.getElementById('paper-name').innerText = paperId;

                // Load formulas
                const formResp = await fetch('/api/formulas?paper_id=' + encodeURIComponent(paperId));
                if (!formResp.ok) {
                    throw new Error('Failed to load formulas');
                }
                const formData = await formResp.json();
                currentFormulas = formData.formulas;
                currentIndex = 0;

                showMessage(`✓ Extracted ${currentFormulas.length} formulas`, 'success');
                setTimeout(() => { document.getElementById('message').innerHTML = ''; }, 2000);
                updatePreview();
            } catch (error) {
                showMessage(`Error: ${error.message}`, 'error');
                currentFormulas = [];
                updatePreview();
            } finally {
                document.getElementById('fetch-btn').disabled = false;
            }
        }

        function showMessage(msg, type) {
            const el = document.getElementById('message');
            el.innerHTML = `<div class="${type}">${msg}</div>`;
            if (type === 'loading') {
                setTimeout(() => { el.innerHTML = ''; }, 3000);
            }
        }

        function updatePreview() {
            const container = document.getElementById('preview-container');
            const navContainer = document.getElementById('nav-container');

            if (currentFormulas.length === 0) {
                container.innerHTML = `
                    <div class="loading">
                        No formulas loaded yet.<br>
                        Paste an arXiv URL above to start.
                    </div>
                `;
                navContainer.style.display = 'none';
                document.getElementById('json-display').innerText =
                    JSON.stringify({ formulas: [] }, null, 2);
                return;
            }

            const formula = currentFormulas[currentIndex];
            container.innerHTML = `
                <div class="formula-preview">
                    <div><strong>${formula.name || 'Formula'}</strong></div>
                    <div class="formula-math">\[${formula.latex}\]</div>
                    <div class="formula-info">
                        ${formula.description || ''}<br>
                        Line ${formula.source_line} in ${formula.source_file || 'source'}
                    </div>
                </div>
            `;

            // Update JSON display
            document.getElementById('json-display').innerText =
                JSON.stringify({ formulas: currentFormulas }, null, 2);

            // Update navigation
            navContainer.style.display = 'flex';
            document.getElementById('formula-index').innerText = currentIndex + 1;
            document.getElementById('formula-total').innerText = currentFormulas.length;

            // Re-render math
            if (window.MathJax) {
                MathJax.typesetPromise().catch(e => console.log(e));
            }
        }

        function prevFormula() {
            if (currentFormulas.length === 0) return;
            currentIndex = (currentIndex - 1 + currentFormulas.length) % currentFormulas.length;
            updatePreview();
        }

        function nextFormula() {
            if (currentFormulas.length === 0) return;
            currentIndex = (currentIndex + 1) % currentFormulas.length;
            updatePreview();
        }

        // Keyboard navigation
        document.addEventListener('keydown', (e) => {
            if (currentFormulas.length === 0) return;
            if (e.key === 'ArrowLeft') prevFormula();
            if (e.key === 'ArrowRight') nextFormula();
        });

        // Enter to fetch
        document.getElementById('arxiv-url').addEventListener('keypress', (e) => {
            if (e.key === 'Enter') fetchPaper();
        });
