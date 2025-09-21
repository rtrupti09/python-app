/**
 * Calendar Validation for UrbanCompany Booking System
 * Enforces Indian timezone and 2-month advance booking limits
 */

class CalendarValidator {
    constructor() {
        this.indianTimezone = 'Asia/Kolkata';
        this.maxAdvanceMonths = 2;
        this.init();
    }

    init() {
        // Set up date input validation
        this.setupDateValidation();
        
        // Set up time input validation
        this.setupTimeValidation();
        
        // Add form submission validation
        this.setupFormValidation();
    }

    /**
     * Get current date in Indian timezone
     */
    getCurrentIndianDate() {
        const now = new Date();
        const indianTime = new Date(now.toLocaleString("en-US", {timeZone: this.indianTimezone}));
        return indianTime;
    }

    /**
     * Format date to YYYY-MM-DD for input min/max attributes
     */
    formatDateForInput(date) {
        const year = date.getFullYear();
        const month = String(date.getMonth() + 1).padStart(2, '0');
        const day = String(date.getDate()).padStart(2, '0');
        return `${year}-${month}-${day}`;
    }

    /**
     * Calculate maximum booking date (2 months from today)
     */
    getMaxBookingDate() {
        const currentDate = this.getCurrentIndianDate();
        const maxDate = new Date(currentDate);
        maxDate.setMonth(maxDate.getMonth() + this.maxAdvanceMonths);
        return maxDate;
    }

    /**
     * Setup date input validation
     */
    setupDateValidation() {
        const dateInputs = document.querySelectorAll('input[type="date"][id*="booking_date"]');
        
        dateInputs.forEach(input => {
            const currentDate = this.getCurrentIndianDate();
            const maxDate = this.getMaxBookingDate();
            
            // Set min and max dates
            input.min = this.formatDateForInput(currentDate);
            input.max = this.formatDateForInput(maxDate);
            
            // Add change event listener for real-time validation
            input.addEventListener('change', (e) => {
                this.validateDateInput(e.target);
            });
            
            // Add input event listener for immediate feedback
            input.addEventListener('input', (e) => {
                this.validateDateInput(e.target);
            });
            
            // Set initial value to today if empty
            if (!input.value) {
                input.value = this.formatDateForInput(currentDate);
            }
        });
    }

    /**
     * Validate date input
     */
    validateDateInput(input) {
        const selectedDate = new Date(input.value);
        const currentDate = this.getCurrentIndianDate();
        const maxDate = this.getMaxBookingDate();
        
        // Debug logging for troubleshooting
        if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
            this.debugDateValidation(selectedDate);
        }
        
        // Reset validation state
        input.classList.remove('is-invalid', 'is-valid');
        
        // Compare only the date part (not time)
        const selectedDateOnly = new Date(selectedDate.getFullYear(), selectedDate.getMonth(), selectedDate.getDate());
        const currentDateOnly = new Date(currentDate.getFullYear(), currentDate.getMonth(), currentDate.getDate());
        const maxDateOnly = new Date(maxDate.getFullYear(), maxDate.getMonth(), maxDate.getDate());
        
        // Check if date is in the past
        if (selectedDateOnly < currentDateOnly) {
            input.classList.add('is-invalid');
            this.showDateError(input, 'Cannot book for past dates. Please select today or a future date.');
            return false;
        }
        
        // Check if date is beyond 2 months
        if (selectedDateOnly > maxDateOnly) {
            input.classList.add('is-invalid');
            this.showDateError(input, `Cannot book more than ${this.maxAdvanceMonths} months in advance.`);
            return false;
        }
        
        // Valid date
        input.classList.add('is-valid');
        this.hideDateError(input);
        return true;
    }

    /**
     * Show date validation error
     */
    showDateError(input, message) {
        // Remove existing error message
        this.hideDateError(input);
        
        // Create error message element
        const errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback date-error';
        errorDiv.textContent = message;
        
        // Insert after the input
        input.parentNode.appendChild(errorDiv);
    }

    /**
     * Hide date validation error
     */
    hideDateError(input) {
        const existingError = input.parentNode.querySelector('.date-error');
        if (existingError) {
            existingError.remove();
        }
    }

    /**
     * Setup time input validation
     */
    setupTimeValidation() {
        const timeInputs = document.querySelectorAll('input[type="time"][id*="booking_time"]');
        
        timeInputs.forEach(input => {
            // Add change event listener
            input.addEventListener('change', (e) => {
                this.validateTimeInput(e.target);
            });
            
            // Add input event listener
            input.addEventListener('input', (e) => {
                this.validateTimeInput(e.target);
            });
        });
    }

    /**
     * Validate time input
     */
    validateTimeInput(input) {
        const dateInput = document.querySelector('input[type="date"][id*="booking_date"]');
        if (!dateInput || !dateInput.value) {
            return true; // Let date validation handle this
        }
        
        const selectedDate = new Date(dateInput.value);
        const currentDate = this.getCurrentIndianDate();
        const selectedTime = input.value;
        
        // Reset validation state
        input.classList.remove('is-invalid', 'is-valid');
        
        // Compare only the date part to check if it's today
        const selectedDateOnly = new Date(selectedDate.getFullYear(), selectedDate.getMonth(), selectedDate.getDate());
        const currentDateOnly = new Date(currentDate.getFullYear(), currentDate.getMonth(), currentDate.getDate());
        
        // If selected date is today, validate time
        if (selectedDateOnly.getTime() === currentDateOnly.getTime()) {
            const currentTime = currentDate.toTimeString().slice(0, 5); // HH:MM format
            
            // Add 30 minutes buffer to current time for booking
            const currentTimeDate = new Date();
            currentTimeDate.setHours(currentDate.getHours(), currentDate.getMinutes() + 30, 0, 0);
            const bufferTime = currentTimeDate.toTimeString().slice(0, 5);
            
            if (selectedTime <= bufferTime) {
                input.classList.add('is-invalid');
                this.showTimeError(input, 'Please select a time at least 30 minutes from now for same-day booking.');
                return false;
            }
        }
        
        // Valid time
        input.classList.add('is-valid');
        this.hideTimeError(input);
        return true;
    }

    /**
     * Show time validation error
     */
    showTimeError(input, message) {
        // Remove existing error message
        this.hideTimeError(input);
        
        // Create error message element
        const errorDiv = document.createElement('div');
        errorDiv.className = 'invalid-feedback time-error';
        errorDiv.textContent = message;
        
        // Insert after the input
        input.parentNode.appendChild(errorDiv);
    }

    /**
     * Hide time validation error
     */
    hideTimeError(input) {
        const existingError = input.parentNode.querySelector('.time-error');
        if (existingError) {
            existingError.remove();
        }
    }

    /**
     * Setup form validation
     */
    setupFormValidation() {
        const forms = document.querySelectorAll('form.needs-validation');
        
        forms.forEach(form => {
            form.addEventListener('submit', (e) => {
                if (!this.validateForm(form)) {
                    e.preventDefault();
                    e.stopPropagation();
                }
                form.classList.add('was-validated');
            });
        });
    }

    /**
     * Validate entire form
     */
    validateForm(form) {
        let isValid = true;
        
        // Validate date inputs
        const dateInputs = form.querySelectorAll('input[type="date"][id*="booking_date"]');
        dateInputs.forEach(input => {
            if (!this.validateDateInput(input)) {
                isValid = false;
            }
        });
        
        // Validate time inputs
        const timeInputs = form.querySelectorAll('input[type="time"][id*="booking_time"]');
        timeInputs.forEach(input => {
            if (!this.validateTimeInput(input)) {
                isValid = false;
            }
        });
        
        return isValid;
    }

    /**
     * Get current Indian time in HH:MM format
     */
    getCurrentIndianTime() {
        const currentDate = this.getCurrentIndianDate();
        return currentDate.toTimeString().slice(0, 5);
    }

    /**
     * Display current Indian time information
     */
    displayTimeInfo() {
        const currentDate = this.getCurrentIndianDate();
        const currentTime = this.getCurrentIndianTime();
        const maxDate = this.getMaxBookingDate();
        
        console.log(`Current Indian Time: ${currentDate.toLocaleDateString()} ${currentTime}`);
        console.log(`Booking available from: ${this.formatDateForInput(currentDate)}`);
        console.log(`Booking available until: ${this.formatDateForInput(maxDate)}`);
        
        // Debug information for troubleshooting
        console.log('=== Calendar Debug Info ===');
        console.log('Local timezone:', Intl.DateTimeFormat().resolvedOptions().timeZone);
        console.log('Indian timezone:', this.indianTimezone);
        console.log('Current local time:', new Date().toLocaleString());
        console.log('Current Indian time:', currentDate.toLocaleString());
        console.log('Date comparison test:');
        console.log('- Today (local):', new Date().toDateString());
        console.log('- Today (Indian):', currentDate.toDateString());
        console.log('==========================');
    }

    /**
     * Debug function to check date validation
     */
    debugDateValidation(selectedDate) {
        const currentDate = this.getCurrentIndianDate();
        const selectedDateOnly = new Date(selectedDate.getFullYear(), selectedDate.getMonth(), selectedDate.getDate());
        const currentDateOnly = new Date(currentDate.getFullYear(), currentDate.getMonth(), currentDate.getDate());
        
        console.log('=== Date Validation Debug ===');
        console.log('Selected date:', selectedDate);
        console.log('Selected date only:', selectedDateOnly);
        console.log('Current Indian date:', currentDate);
        console.log('Current date only:', currentDateOnly);
        console.log('Is same day?', selectedDateOnly.getTime() === currentDateOnly.getTime());
        console.log('Is selected < current?', selectedDateOnly < currentDateOnly);
        console.log('============================');
    }
}

// Initialize calendar validator when DOM is loaded
document.addEventListener('DOMContentLoaded', function() {
    window.calendarValidator = new CalendarValidator();
    
    // Display time info in console for debugging
    if (window.location.hostname === 'localhost' || window.location.hostname === '127.0.0.1') {
        window.calendarValidator.displayTimeInfo();
    }
});

// Export for use in other scripts
if (typeof module !== 'undefined' && module.exports) {
    module.exports = CalendarValidator;
} 