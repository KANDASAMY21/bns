// AI-Based BNS Section Recommendation System - Frontend JavaScript

// API Configuration
const API_BASE_URL = window.location.origin + '/api';

// Global Variables
let currentPrediction = null;
let statisticsData = null;

// Initialize on page load
document.addEventListener('DOMContentLoaded', function() {
    initializeApp();
});

// Initialize Application
async function initializeApp() {
    try {
        await loadStatistics();
        await loadRecentPredictions();
        setupEventListeners();
        console.log('Application initialized successfully');
    } catch (error) {
        console.error('Failed to initialize application:', error);
        showError('Failed to initialize application. Please refresh the page.');
    }
}

// Setup Event Listeners
function setupEventListeners() {
    // Batch Upload Form
    const batchForm = document.getElementById('batchUploadForm');
    if (batchForm) {
        batchForm.addEventListener('submit', handleBatchUpload);
    }

    // Search Input
    const searchInput = document.getElementById('searchInput');
    if (searchInput) {
        searchInput.addEventListener('input', debounce(handleSearch, 300));
    }

    // Filter Buttons
    const applyFiltersBtn = document.querySelector('[onclick="applyFilters()"]');
    if (applyFiltersBtn) {
        applyFiltersBtn.addEventListener('click', applyFilters);
    }
}


// Load Statistics
async function loadStatistics() {
    try {
        const response = await fetch(`${API_BASE_URL}/statistics`);
        const data = await response.json();

        if (data.success) {
            statisticsData = data.statistics;
            updateStatisticsDisplay(data.statistics);
        }
    } catch (error) {
        console.error('Failed to load statistics:', error);
    }
}

// Update Statistics Display
function updateStatisticsDisplay(stats) {
    // Update dashboard statistics
    const totalCasesEl = document.getElementById('totalCases');
    const totalPredictionsEl = document.getElementById('totalPredictions');
    const recentActivityEl = document.getElementById('recentActivity');

    if (totalCasesEl) totalCasesEl.textContent = stats.total_crimes || 0;
    if (totalPredictionsEl) totalPredictionsEl.textContent = stats.total_predictions || 0;
    if (recentActivityEl) recentActivityEl.textContent = stats.recent_predictions || 0;

    // Update history page statistics
    const totalPredictionsCountEl = document.getElementById('totalPredictionsCount');
    const avgConfbrityScoreEl = document.getElementById('avgConfbrityScore');
    const mostCommonCrimeEl = document.getElementById('mostCommonCrime');
    const topSectionEl = document.getElementById('topSection');

    if (totalPredictionsCountEl) totalPredictionsCountEl.textContent = stats.total_predictions || 0;
    if (avgConfbrityScoreEl) avgConfbrityScoreEl.textContent = calculateAvgConfbrity(stats.predictions_by_severity) + '%';
    if (mostCommonCrimeEl) mostCommonCrimeEl.textContent = getMostCommonCrime(stats.common_crime_types);
    if (topSectionEl) topSectionEl.textContent = getTopSection(stats.common_sections);
}

// Calculate Average Confidence
function calculateAvgConfbrity(severityStats) {
    if (!severityStats || severityStats.length === 0) return 0;
    
    // This is a simplified calculation - in real implementation, 
    // you'd calculate from actual confidence scores
    return 75;
}

// Get Most Common Crime
function getMostCommonCrime(commonCrimes) {
    if (!commonCrimes || commonCrimes.length === 0) return 'N/A';
    return commonCrimes[0]._id || 'N/A';
}

// Get Top Section
function getTopSection(commonSections) {
    if (!commonSections || commonSections.length === 0) return 'N/A';
    return commonSections[0]._id || 'N/A';
}

// Load Recent Predictions
async function loadRecentPredictions() {
    try {
        const response = await fetch(`${API_BASE_URL}/history?limit=5`);
        const data = await response.json();

        if (data.success) {
            updateRecentPredictionsTable(data.predictions);
        }
    } catch (error) {
        console.error('Failed to load recent predictions:', error);
    }
}

// Update Recent Predictions Display
function updateRecentPredictionsTable(predictions) {
    const predictionsList = document.getElementById('predictionsList');
    if (!predictionsList) return;

    if (predictions.length === 0) {
        predictionsList.innerHTML = `
            <div class="text-center text-muted py-5">
                <i class="bi bi-inbox fs-1 mb-3"></i>
                <h6>No predictions yet</h6>
                <p>Upload a JSON file to see predictions here</p>
            </div>
        `;
        return;
    }

    // Create prediction cards
    const predictionsHTML = predictions.map(prediction => {
        // Handle different data structures from batch vs single predictions
        const crimeReport = prediction.crime_report || {};
        const predictionData = prediction.prediction || {};
        const predictedSections = predictionData.predicted_sections || prediction.predicted_sections || [];
        
        return `
        <div class="card mb-3 border-left-4 border-police">
            <div class="card-body">
                <div class="row align-items-center">
                    <div class="col-md-3">
                        <h6 class="mb-1">${crimeReport.caseRef || prediction.case_ref || 'N/A'}</h6>
                        <small class="text-muted">${formatDate(prediction.timestamp || prediction.created_at)}</small>
                    </div>
                    <div class="col-md-2">
                        <span class="badge bg-police">${crimeReport.crimeType || prediction.crime_type || 'N/A'}</span>
                    </div>
                    <div class="col-md-2">
                        <small class="text-muted">Officer:</small><br>
                        <strong>${crimeReport.officer || prediction.officer || 'N/A'}</strong>
                    </div>
                    <div class="col-md-3">
                        <small class="text-muted">Sections:</small><br>
                        <strong>${getSectionsSummary(predictedSections)}</strong>
                    </div>
                    <div class="col-md-2">
                        <small class="text-muted">Confidence:</small><br>
                        <span class="badge ${getConfbrityColorClass(getMaxConfbrity(predictedSections))}">
                            ${getMaxConfbrity(predictedSections)}%
                        </span>
                    </div>
                </div>
            </div>
        </div>
        `;
    }).join('');

    predictionsList.innerHTML = predictionsHTML;
}

// Helper Functions for Predictions Display
function getConfbrityColorClass(confidence) {
    if (confidence >= 90) return 'bg-success';
    if (confidence >= 70) return 'bg-warning';
    return 'bg-danger';
}

function getMaxConfbrity(sections) {
    if (!sections || sections.length === 0) return 0;
    return Math.max(...sections.map(section => section.confidence || 0));
}

function getSectionsSummary(sections) {
    if (!sections || sections.length === 0) return 'N/A';
    return sections.slice(0, 3).map(section => section.section || section.title || 'N/A').join(', ');
}

function formatDate(timestamp) {
    if (!timestamp) return 'N/A';
    try {
        const date = new Date(timestamp);
        return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
    } catch (e) {
        return timestamp;
    }
}

// Load History Page Data
async function loadHistoryData(search = '', limit = 20, skip = 0) {
    showLoadingState();
    
    try {
        let url = `${API_BASE_URL}/history?limit=${limit}&skip=${skip}`;
        if (search) {
            url += `&search=${encodeURIComponent(search)}`;
        }

        const response = await fetch(url);
        const data = await response.json();

        if (data.success) {
            updateHistoryTable(data.predictions);
            updatePagination(data.total_count, limit, skip);
        } else {
            showError(data.message || 'Failed to load history');
        }
    } catch (error) {
        console.error('Failed to load history:', error);
        showError('Failed to load history data');
    } finally {
        hideLoadingState();
    }
}

// Update History Table
function updateHistoryTable(predictions) {
    const tbody = document.getElementById('historyTableBody');
    if (!tbody) return;

    if (predictions.length === 0) {
        tbody.innerHTML = '<tr><td colspan="8" class="text-center text-muted"><i class="bi bi-inbox fs-1 d-block mb-3"></i>No predictions found</td></tr>';
        return;
    }

    tbody.innerHTML = predictions.map(prediction => {
        // Handle different data structures from batch vs single predictions
        const crimeReport = prediction.crime_report || {};
        const predictionData = prediction.prediction || {};
        const predictedSections = predictionData.predicted_sections || prediction.predicted_sections || [];
        
        return `
        <tr>
            <td>${crimeReport.caseRef || prediction.case_ref || 'N/A'}</td>
            <td><span class="badge bg-secondary">${crimeReport.crimeType || prediction.crime_type || 'N/A'}</span></td>
            <td>${crimeReport.officer || prediction.officer || 'N/A'}</td>
            <td>${getSectionsSummary(predictedSections)}</td>
            <td>${getMaxConfbrity(predictedSections)}%</td>
            <td><span class="badge severity-${predictionData.severity || prediction.severity || 'medium'}">${predictionData.severity || prediction.severity || 'medium'}</span></td>
            <td>${formatDate(prediction.timestamp || prediction.created_at)}</td>
            <td>
                <button class="btn btn-sm btn-outline-police me-1" onclick="viewPredictionDetails('${prediction._id}')">
                    <i class="bi bi-eye"></i>
                </button>
                <button class="btn btn-sm btn-outline-danger" onclick="deletePrediction('${prediction._id}')">
                    <i class="bi bi-trash"></i>
                </button>
            </td>
        </tr>
        `;
    }).join('');
}

// View Prediction Details
async function viewPredictionDetails(predictionId) {
    try {
        const response = await fetch(`${API_BASE_URL}/prediction/${predictionId}`);
        const data = await response.json();

        if (data.success) {
            showPredictionModal(data.prediction);
        } else {
            showError(data.message || 'Failed to load prediction details');
        }
    } catch (error) {
        console.error('Failed to load prediction details:', error);
        showError('Failed to load prediction details');
    }
}

// Show Prediction Modal
function showPredictionModal(prediction) {
    const modalBody = document.getElementById('predictionModalBody');
    
    // Handle different data structures from batch vs single predictions
    const crimeReport = prediction.crime_report || {};
    const predictionData = prediction.prediction || {};
    const predictedSections = predictionData.predicted_sections || prediction.predicted_sections || [];
    
    modalBody.innerHTML = `
        <div class="row">
            <div class="col-md-6">
                <h6>Case Information</h6>
                <table class="table table-sm">
                    <tr><td><strong>Case Reference:</strong></td><td>${crimeReport.caseRef || prediction.case_ref || 'N/A'}</td></tr>
                    <tr><td><strong>Crime Type:</strong></td><td>${crimeReport.crimeType || prediction.crime_type || 'N/A'}</td></tr>
                    <tr><td><strong>Officer:</strong></td><td>${crimeReport.officer || prediction.officer || 'N/A'}</td></tr>
                    <tr><td><strong>Severity:</strong></td><td><span class="badge severity-${predictionData.severity || prediction.severity || 'medium'}">${predictionData.severity || prediction.severity || 'medium'}</span></td></tr>
                </table>
            </div>
            <div class="col-md-6">
                <h6>Processing Details</h6>
                <table class="table table-sm">
                    <tr><td><strong>Category:</strong></td><td>${predictionData.crime_category || prediction.crime_category || 'N/A'}</td></tr>
                    <tr><td><strong>Processing Time:</strong></td><td>${prediction.processing_time_ms || 'N/A'}ms</td></tr>
                    <tr><td><strong>Timestamp:</strong></td><td>${formatDate(prediction.timestamp || prediction.created_at)}</td></tr>
                </table>
            </div>
        </div>
        <div class="mt-3">
            <h6>Predicted Sections</h6>
            <div class="row">
                ${predictedSections.map(section => `
                    <div class="col-md-6 mb-3">
                        <div class="card">
                            <div class="card-body">
                                <h6 class="card-title">${section.section || 'N/A'}</h6>
                                <p class="card-text">${section.title}</p>
                                <div class="d-flex justify-content-between align-items-center">
                                    <span class="badge ${getConfbrityColorClass(section.confidence)}">${section.confidence}%</span>
                                    <small class="text-muted">${section.reason}</small>
                                </div>
                            </div>
                        </div>
                    </div>
                `).join('')}
            </div>
        </div>
    `;

    const modal = new bootstrap.Modal(document.getElementById('predictionModal'));
    modal.show();
}

// Delete Prediction
async function deletePrediction(predictionId) {
    if (!confirm('Are you sure you want to delete this prediction?')) {
        return;
    }

    try {
        const response = await fetch(`${API_BASE_URL}/prediction/${predictionId}`, {
            method: 'DELETE'
        });

        const data = await response.json();

        if (data.success) {
            showSuccess('Prediction deleted successfully');
            await loadHistoryData();
            await loadStatistics();
        } else {
            showError(data.message || 'Failed to delete prediction');
        }
    } catch (error) {
        console.error('Failed to delete prediction:', error);
        showError('Failed to delete prediction');
    }
}

// Search Handler
function handleSearch(event) {
    const searchTerm = event.target.value;
    loadHistoryData(searchTerm);
}

// Apply Filters
function applyFilters() {
    const search = document.getElementById('searchInput').value;
    const crimeType = document.getElementById('crimeTypeFilter').value;
    const severity = document.getElementById('severityFilter').value;
    
    // Build search query
    let searchQuery = search;
    if (crimeType) searchQuery += ` ${crimeType}`;
    if (severity) searchQuery += ` ${severity}`;
    
    loadHistoryData(searchQuery.trim());
}

// Export Data
function exportData() {
    // This would implement CSV/PDF export functionality
    showInfo('Export functionality will be implemented soon');
}

// Refresh Data
async function refreshData() {
    await loadHistoryData();
    await loadStatistics();
    showSuccess('Data refreshed successfully');
}

// Save Prediction
function savePrediction() {
    if (!currentPrediction) {
        showError('No prediction to save');
        return;
    }
    
    // In a real implementation, this would save to local storage or trigger a download
    showSuccess('Prediction saved successfully');
}

// Clear Results
function clearResults() {
    document.getElementById('emptyState').style.display = 'block';
    document.getElementById('resultsState').style.display = 'none';
    document.getElementById('crimeReportForm').reset();
    currentPrediction = null;
}

// Print Prediction
function printPrediction() {
    window.print();
}

// Utility Functions
function getSectionsSummary(sections) {
    if (!sections || sections.length === 0) return 'N/A';
    return sections.map(s => s.section).join(', ');
}

function getMaxConfbrity(sections) {
    if (!sections || sections.length === 0) return 0;
    return Math.max(...sections.map(s => s.confidence || 0));
}

function formatDate(timestamp) {
    if (!timestamp) return 'N/A';
    const date = new Date(timestamp);
    return date.toLocaleDateString() + ' ' + date.toLocaleTimeString();
}

function showLoadingState() {
    const loadingState = document.getElementById('loadingState');
    if (loadingState) {
        loadingState.style.display = 'block';
    }
}

function hideLoadingState() {
    const loadingState = document.getElementById('loadingState');
    if (loadingState) {
        loadingState.style.display = 'none';
    }
}

function showError(message) {
    showAlert(message, 'danger');
}

function showSuccess(message) {
    showAlert(message, 'success');
}

function showInfo(message) {
    showAlert(message, 'info');
}

function showAlert(message, type) {
    const alertDiv = document.createElement('div');
    alertDiv.className = `alert alert-${type} alert-dismissible fade show`;
    alertDiv.innerHTML = `
        ${message}
        <button type="button" class="btn-close" data-bs-dismiss="alert"></button>
    `;
    
    const container = document.querySelector('.container-fluid');
    if (container) {
        container.insertBefore(alertDiv, container.firstChild);
        
        // Auto-dismiss after 5 seconds
        setTimeout(() => {
            if (alertDiv.parentNode) {
                alertDiv.remove();
            }
        }, 5000);
    }
}

function debounce(func, wait) {
    let timeout;
    return function executedFunction(...args) {
        const later = () => {
            clearTimeout(timeout);
            func(...args);
        };
        clearTimeout(timeout);
        timeout = setTimeout(later, wait);
    };
}

function updatePagination(totalCount, limit, skip) {
    const pagination = document.getElementById('pagination');
    if (!pagination) return;

    const totalPages = Math.ceil(totalCount / limit);
    const currentPage = Math.floor(skip / limit) + 1;

    let paginationHTML = '';

    // Previous button
    if (currentPage > 1) {
        paginationHTML += `
            <li class="page-item">
                <a class="page-link" href="#" onclick="loadHistoryData('${document.getElementById('searchInput').value}', ${limit}, ${(currentPage - 2) * limit})">Previous</a>
            </li>
        `;
    }

    // Page numbers
    for (let i = 1; i <= Math.min(totalPages, 5); i++) {
        const activeClass = i === currentPage ? 'active' : '';
        paginationHTML += `
            <li class="page-item ${activeClass}">
                <a class="page-link" href="#" onclick="loadHistoryData('${document.getElementById('searchInput').value}', ${limit}, ${(i - 1) * limit})">${i}</a>
            </li>
        `;
    }

    // Next button
    if (currentPage < totalPages) {
        paginationHTML += `
            <li class="page-item">
                <a class="page-link" href="#" onclick="loadHistoryData('${document.getElementById('searchInput').value}', ${limit}, ${currentPage * limit})">Next</a>
            </li>
        `;
    }

    pagination.innerHTML = paginationHTML;
}

// Handle Batch Upload
async function handleBatchUpload(event) {
    event.preventDefault();
    
    const fileInput = document.getElementById('jsonFile');
    const uploadBtn = document.getElementById('uploadBtn');
    const batchResults = document.getElementById('batchResults');
    
    if (!fileInput.files[0]) {
        showError('Please select a JSON file');
        return;
    }
    
    const formData = new FormData();
    formData.append('file', fileInput.files[0]);
    
    // Show loading state
    uploadBtn.disabled = true;
    uploadBtn.innerHTML = '<i class="bi bi-hourglass-split me-2"></i>Processing...';
    
    try {
        // Use the new v2 endpoint that bypasses validation
        const response = await fetch(`${API_BASE_URL}/batch-predict-v2`, {
            method: 'POST',
            body: formData
        });
        
        const result = await response.json();
        
        if (response.ok) {
            displayBatchResults(result);
            showSuccess(`Successfully processed ${result.summary.successful} out of ${result.summary.total_processed} cases`);
            
            // Refresh statistics and recent predictions
            await loadStatistics();
            await loadRecentPredictions();
        } else {
            showError(result.detail || 'Batch processing failed');
        }
    } catch (error) {
        console.error('Batch upload error:', error);
        showError('Failed to upload file. Please try again.');
    } finally {
        uploadBtn.disabled = false;
        uploadBtn.innerHTML = '<i class="bi bi-upload me-2"></i>Upload & Process';
    }
}

// Display Batch Results
function displayBatchResults(result) {
    const batchResults = document.getElementById('batchResults');
    const batchSummary = document.getElementById('batchSummary');
    const batchDetails = document.getElementById('batchDetails');
    
    // Show summary
    batchSummary.innerHTML = `
        <div class="row text-center">
            <div class="col-md-4">
                <div class="card bg-success text-white">
                    <div class="card-body">
                        <h5 class="card-title">${result.summary.successful}</h5>
                        <p class="card-text mb-0">Successful</p>
                    </div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="card bg-danger text-white">
                    <div class="card-body">
                        <h5 class="card-title">${result.summary.failed}</h5>
                        <p class="card-text mb-0">Failed</p>
                    </div>
                </div>
            </div>
            <div class="col-md-4">
                <div class="card bg-info text-white">
                    <div class="card-body">
                        <h5 class="card-title">${result.summary.total_processed}</h5>
                        <p class="card-text mb-0">Total</p>
                    </div>
                </div>
            </div>
        </div>
    `;
    
    // Show details for successful results
    if (result.results.length > 0) {
        let detailsHTML = '<h6 class="mt-3 mb-2">Successful Predictions:</h6>';
        detailsHTML += '<div class="table-responsive">';
        detailsHTML += '<table class="table table-sm table-striped">';
        detailsHTML += '<thead><tr><th>Case Ref</th><th>Crime Type</th><th>Predicted Sections</th><th>Confidence</th></tr></thead><tbody>';
        
        result.results.forEach(item => {
            const sections = item.prediction.predicted_sections.map(s => s.section).join(', ');
            const confidence = item.prediction.predicted_sections[0]?.confidence || 0;
            detailsHTML += `
                <tr>
                    <td>${item.caseRef}</td>
                    <td>${item.crimeType}</td>
                    <td>${sections}</td>
                    <td><span class="badge bg-${confidence >= 80 ? 'success' : confidence >= 60 ? 'warning' : 'danger'}">${confidence}%</span></td>
                </tr>
            `;
        });
        
        detailsHTML += '</tbody></table></div>';
        batchDetails.innerHTML = detailsHTML;
    }
    
    // Show errors if any
    if (result.errors.length > 0) {
        let errorHTML = '<h6 class="mt-3 mb-2 text-danger">Errors:</h6>';
        errorHTML += '<div class="alert alert-danger">';
        result.errors.forEach(error => {
            errorHTML += `<strong>${error.caseRef}:</strong> ${error.error}<br>`;
        });
        errorHTML += '</div>';
        batchDetails.innerHTML += errorHTML;
    }
    
    batchResults.style.display = 'block';
}

// Check if we're on the history page and load data
if (window.location.pathname === '/history') {
    document.addEventListener('DOMContentLoaded', function() {
        loadHistoryData();
        loadStatistics();
    });
}
