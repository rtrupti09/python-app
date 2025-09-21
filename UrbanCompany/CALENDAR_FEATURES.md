# Calendar Booking Features

## Overview
The UrbanCompany booking system now includes advanced calendar validation that enforces Indian timezone and booking restrictions.

## Features

### 1. Indian Timezone Support
- All date and time calculations use Indian Standard Time (IST)
- Timezone: `Asia/Kolkata`
- Ensures accurate booking times regardless of user's location

### 2. Booking Date Restrictions
- **Minimum Date**: Today (current date in IST)
- **Maximum Date**: 2 months from today
- Past dates are automatically disabled
- Future dates beyond 2 months are automatically disabled

### 3. Time Validation
- For today's date: Only future times are allowed
- For future dates: Any time is allowed
- Real-time validation with immediate feedback

### 4. Visual Feedback
- Green checkmark for valid selections
- Red X for invalid selections
- Clear error messages explaining restrictions
- Bootstrap validation styling

## Implementation

### Files Added/Modified

#### New Files:
1. `static/js/calendar-validation.js` - Main calendar validation logic
2. `static/css/calendar-validation.css` - Styling for validation states
3. `templates/calendar_test.html` - Test page for calendar functionality
4. `CALENDAR_FEATURES.md` - This documentation

#### Modified Files:
1. `templates/base.html` - Added calendar validation CSS and JS
2. `templates/book_service.html` - Added booking range info box
3. `templates/add_to_cart.html` - Added booking range info box
4. `views.py` - Added calendar test view
5. `urls.py` - Added calendar test URL

### JavaScript Class: CalendarValidator

The main functionality is implemented in the `CalendarValidator` class with the following methods:

- `getCurrentIndianDate()` - Gets current date in IST
- `getMaxBookingDate()` - Calculates maximum booking date (2 months ahead)
- `validateDateInput()` - Validates date selections
- `validateTimeInput()` - Validates time selections
- `setupDateValidation()` - Sets up date input event listeners
- `setupTimeValidation()` - Sets up time input event listeners
- `setupFormValidation()` - Sets up form submission validation

## Usage

### For Users:
1. Navigate to any booking page (book service or add to cart)
2. The date picker will automatically show only valid dates
3. Select a date within the allowed range
4. Select a time (must be future time if booking for today)
5. Real-time validation will show success/error states

### For Developers:
1. The calendar validation is automatically applied to all forms with class `needs-validation`
2. Date inputs with `id` containing "booking_date" are automatically validated
3. Time inputs with `id` containing "booking_time" are automatically validated
4. The validator is available globally as `window.calendarValidator`

## Testing

### Test Page:
Visit `/calendar-test/` to test the calendar functionality:
- Shows current IST time
- Demonstrates date and time validation
- Displays booking range information
- Allows testing of validation rules

### Manual Testing:
1. Try selecting past dates - should show error
2. Try selecting dates beyond 2 months - should show error
3. Try selecting past times for today - should show error
4. Try selecting valid dates/times - should show success

## Browser Compatibility

- Modern browsers with ES6 support
- Requires `toLocaleString()` with timezone support
- Fallback to local time if timezone API not available

## Configuration

### Changing Booking Window:
To modify the 2-month advance booking limit, edit the `maxAdvanceMonths` property in `CalendarValidator`:

```javascript
class CalendarValidator {
    constructor() {
        this.maxAdvanceMonths = 2; // Change this value
        // ...
    }
}
```

### Changing Timezone:
To use a different timezone, modify the `indianTimezone` property:

```javascript
class CalendarValidator {
    constructor() {
        this.indianTimezone = 'Asia/Kolkata'; // Change this value
        // ...
    }
}
```

## Error Messages

The system provides clear error messages for different validation failures:

- **Past Date**: "Cannot book for past dates. Please select today or a future date."
- **Future Date Limit**: "Cannot book more than 2 months in advance."
- **Past Time**: "Cannot book for past time. Please select a future time."

## Integration

The calendar validation integrates seamlessly with existing Django forms:
- No changes required to existing form processing
- Works with Django's built-in form validation
- Maintains existing CSRF protection and security features
- Compatible with existing Bootstrap styling 