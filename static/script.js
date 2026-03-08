// ============================================
// EWIE Frontend JavaScript
// ============================================

// Handle file upload
function analyzeCSV() {
    const fileInput = document.getElementById('csvFile');
    const file = fileInput.files[0];

    if (!file) {
        alert('Please select a CSV file');
        return;
    }

    const formData = new FormData();
    formData.append('file', file);

    // Show loading
    const analyzeBtn = document.querySelector('[onclick="analyzeCSV()"]');
    const originalText = analyzeBtn.innerHTML;
    analyzeBtn.innerHTML = '⏳ Analyzing...';
    analyzeBtn.disabled = true;

    // Send to backend
    fetch('/api/analyze', {
        method: 'POST',
        body: formData
    })
        .then(response => response.json())
        .then(data => {
            if (data.error) {
                alert('Error: ' + data.error);
            } else {
                // Show results
                showResults(data);

                // Enable downloads
                if (data.download_urls.full_results) {
                    window.open(data.download_urls.full_results, '_blank');
                }
            }
        })
        .catch(error => {
            alert('Error uploading file: ' + error);
        })
        .finally(() => {
            analyzeBtn.innerHTML = originalText;
            analyzeBtn.disabled = false;
        });
}

// Display results on page
function showResults(data) {
    // Create or update results section
    let resultsDiv = document.getElementById('analysis-results');

    if (!resultsDiv) {
        resultsDiv = document.createElement('div');
        resultsDiv.id = 'analysis-results';
        resultsDiv.className = 'mt-4 p-3 border rounded';
        document.querySelector('.hero-section .col-lg-6.mt-5').appendChild(resultsDiv);
    }

    resultsDiv.innerHTML = `
        <h5>📊 Analysis Complete</h5>
        <p>Records Processed: <strong>${data.records_processed}</strong></p>
        <div class="row">
            <div class="col-6">
                <span class="badge bg-danger">CRITICAL: ${data.statistics.critical}</span>
            </div>
            <div class="col-6">
                <span class="badge bg-warning">HIGH: ${data.statistics.high}</span>
            </div>
            <div class="col-6 mt-2">
                <span class="badge bg-info">MEDIUM: ${data.statistics.medium}</span>
            </div>
            <div class="col-6 mt-2">
                <span class="badge bg-success">LOW: ${data.statistics.low}</span>
            </div>
        </div>
        ${data.download_urls.critical_alerts ?
            `<a href="${data.download_urls.critical_alerts}" class="btn btn-danger mt-3">⬇ Download Critical Alerts</a>` :
            ''}
    `;
}

// Handle contact form
document.addEventListener('DOMContentLoaded', function () {
    const contactForm = document.querySelector('#contact .card');
    if (contactForm) {
        const sendBtn = contactForm.querySelector('button');
        sendBtn.addEventListener('click', function () {
            const inputs = contactForm.querySelectorAll('input, textarea');
            const data = {};
            inputs.forEach(input => {
                data[input.placeholder] = input.value;
            });

            fetch('/api/contact', {
                method: 'POST',
                headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify(data)
            })
                .then(response => response.json())
                .then(data => {
                    alert('Thank you! We\'ll contact you soon.');
                    inputs.forEach(input => input.value = '');
                });
        });
    }
});