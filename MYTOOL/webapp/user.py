from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from datetime import datetime

from database_user_service import DatabaseUserManager
from forms import SavedPropertyForm
import os
from railway_config import RailwayProductionConfig

# Initialize database user manager
db_url = os.environ.get('DATABASE_URL') or RailwayProductionConfig.DATABASE_URL

user = Blueprint('user', __name__)

@user.route('/profile', methods=['GET'])
@login_required
def profile():
    """Display user profile"""
    return render_template('user/profile.html', title='Profile')

@user.route('/update_phone', methods=['POST'])
@login_required
def update_phone():
    """Update user's phone number"""
    try:
        phone_number = request.form.get('phone_number', '').strip()
        # Use the app's user_manager (which will be Database or File based)
        from flask import current_app
        user_manager = current_app.user_service.user_manager
        
        # Update the user's phone number
        user_manager.update_user(current_user.email, phone_number=phone_number)

        flash('Phone number updated successfully', 'success')
    except Exception as e:
        print(f"Error updating phone number: {str(e)}")
        flash('An error occurred while updating your phone number. Please try again.', 'danger')

    return redirect(url_for('user.profile'))

@user.route('/saved_properties')
@login_required
def saved_properties():
    """Redirect to new robust saved properties system"""
    from flask import redirect, url_for
    return redirect(url_for('saved_properties_enhanced.saved_properties'))

@user.route('/api/property/saved_status', methods=['GET'])
@login_required
def check_saved_status():
    """Check if a property is saved by the current user"""
    try:
        address = request.args.get('address')
        if not address:
            return jsonify({'error': 'Address is required'}), 400
        
        # Use the app's user_manager (which will be Database or File based)
        from flask import current_app
        user_manager = current_app.user_service.user_manager
        existing_property = user_manager.get_property_by_address(current_user.email, address)
        
        return jsonify({
            'is_saved': existing_property is not None,
            'property_id': existing_property['id'] if existing_property else None
        })
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@user.route('/api/property/toggle_save', methods=['POST'])
@login_required
def toggle_save_property():
    """Toggle save status for a property"""
    try:
        data = request.get_json()
        
        if not data:
            return jsonify({'error': 'No data provided'}), 400
        
        # Handle both old and new data structures
        if 'property_data' in data:
            # Old structure
            property_data = data['property_data']
            if 'address' not in property_data:
                return jsonify({'error': 'Property address is required'}), 400
            address = property_data['address']
        elif 'address' in data:
            # New structure from API-based results
            address = data['address']
            property_data = data
        else:
            return jsonify({'error': 'Property address is required'}), 400
        
        file_manager = DatabaseUserManager(db_url)
        existing_property = file_manager.get_property_by_address(current_user.email, address)
        
        if existing_property:
            # Property exists, remove it
            success = file_manager.delete_user_property(current_user.email, existing_property.get('id'))
            if success:
                return jsonify({'success': True, 'is_saved': False, 'message': 'Property removed from saved properties'})
            else:
                return jsonify({'success': False, 'error': 'Failed to remove property'}), 500
        else:
            # Property doesn't exist, save it with enhanced data processing
            try:
                file_manager = DatabaseUserManager(db_url)
                property_data = data.get('property_data', {})
                calculations = data.get('calculations', {})

                # Clean the data first
                for obj in [property_data, calculations]:
                    keys_to_remove = []
                    for key, value in obj.items():
                        if value is None or (isinstance(value, str) and len(value) > 10000):
                            keys_to_remove.append(key)

                    for key in keys_to_remove:
                        obj.pop(key, None)

                # Enhance property data with comprehensive metric extraction
                try:
                    from property_save_enhancer import enhance_property_for_saving
                    enhanced_data = enhance_property_for_saving(property_data, calculations)
                    print(f"[DEBUG] Enhanced property data with extracted metrics")
                except ImportError:
                    print(f"[WARNING] Property enhancer not available, using basic data")
                    enhanced_data = {
                        'raw_property_data': property_data,
                        'raw_calculations': calculations,
                        'data_version': '1.0'
                    }

                print(f"[DEBUG] Saving property for user {current_user.username}")
                print(f"[DEBUG] Address: {data.get('address')}")
                print(f"[DEBUG] Enhanced data keys: {list(enhanced_data.keys())}")

                saved_property = file_manager.save_user_property(
                    current_user.email,
                    data.get('address'),
                    enhanced_data,  # Use enhanced data instead of raw calculations
                    enhanced_data,  # Pass enhanced data as calculations too for compatibility
                    data.get('notes', '')
                )

                if saved_property:
                    print(f"[DEBUG] Property saved successfully with ID: {saved_property['id']}")
                    return jsonify({'success': True, 'is_saved': True, 'message': 'Property saved successfully'})
                else:
                    print(f"[ERROR] save_user_property returned None")
                    return jsonify({'success': False, 'error': 'Failed to save property to database'}), 500
            except Exception as e:
                import traceback
                error_traceback = traceback.format_exc()
                print(f"[ERROR] Error saving property: {str(e)}")
                print(f"[ERROR] Traceback: {error_traceback}")
                return jsonify({'success': False, 'error': f'Error: {str(e)}'}), 500
    except Exception as e:
        import traceback
        error_traceback = traceback.format_exc()
        print(f"[ERROR] Unexpected error in save_property: {str(e)}")
        print(f"[ERROR] Traceback: {error_traceback}")
        return jsonify({'success': False, 'error': 'An error occurred while saving the property. Please try again.'}), 500

@user.route('/delete_property/<property_id>', methods=['POST'])
@login_required
def delete_property(property_id):
    """Delete a saved property - ROBUST IMPLEMENTATION"""
    try:
        print(f"[DEBUG] 🔥 DELETE REQUEST: User {current_user.email} attempting to delete property {property_id}")
        
        # Validate property_id
        if not property_id or property_id.strip() == '':
            print(f"[ERROR] Invalid property_id: '{property_id}'")
            return jsonify({'success': False, 'error': 'Invalid property ID'}), 400
        
        # Get database manager
        file_manager = DatabaseUserManager(db_url)
        
        # First, verify the property exists and belongs to the user
        try:
            with file_manager.get_db_connection() as conn:
                with conn.cursor() as cursor:
                    # Get user ID
                    cursor.execute("SELECT id FROM users WHERE email = %s", (current_user.email,))
                    user_data = cursor.fetchone()
                    if not user_data:
                        print(f"[ERROR] User {current_user.email} not found in database")
                        return jsonify({'success': False, 'error': 'User not found'}), 404
                    
                    user_id = user_data[0]
                    print(f"[DEBUG] Found user_id: {user_id}")
                    
                    # Check if property exists and belongs to user
                    cursor.execute("""
                        SELECT property_id, address 
                        FROM saved_properties 
                        WHERE user_id = %s AND property_id = %s
                    """, (user_id, property_id))
                    
                    property_data = cursor.fetchone()
                    if not property_data:
                        print(f"[ERROR] Property {property_id} not found for user {current_user.email}")
                        return jsonify({'success': False, 'error': 'Property not found or access denied'}), 404
                    
                    property_address = property_data[1]
                    print(f"[DEBUG] Found property: {property_address} (ID: {property_id})")
                    
                    # Delete the property
                    cursor.execute("""
                        DELETE FROM saved_properties 
                        WHERE user_id = %s AND property_id = %s
                    """, (user_id, property_id))
                    
                    deleted_count = cursor.rowcount
                    conn.commit()
                    
                    if deleted_count > 0:
                        print(f"[SUCCESS] ✅ Deleted property {property_id} ({property_address}) for user {current_user.email}")
                        return jsonify({
                            'success': True, 
                            'message': f'Property "{property_address}" deleted successfully',
                            'property_id': property_id,
                            'deleted_count': deleted_count
                        })
                    else:
                        print(f"[ERROR] No rows deleted for property {property_id}")
                        return jsonify({'success': False, 'error': 'Property could not be deleted'}), 500
                        
        except Exception as db_error:
            print(f"[ERROR] Database error during deletion: {str(db_error)}")
            import traceback
            print(f"[ERROR] Full traceback: {traceback.format_exc()}")
            return jsonify({'success': False, 'error': f'Database error: {str(db_error)}'}), 500
            
    except Exception as e:
        print(f"[ERROR] Unexpected error deleting property: {str(e)}")
        import traceback
        print(f"[ERROR] Full traceback: {traceback.format_exc()}")
        return jsonify({'success': False, 'error': f'Unexpected error: {str(e)}'}), 500

@user.route('/update_notes/<property_id>', methods=['POST'])
@login_required
def update_notes(property_id):
    """Update notes for a saved property"""
    try:
        # Check if request is JSON
        if request.headers.get('Content-Type') == 'application/json':
            data = request.get_json()
            notes = data.get('notes', '')
        else:
            form = SavedPropertyForm()
            if form.validate_on_submit():
                notes = form.notes.data
            else:
                if request.headers.get('Content-Type') == 'application/json':
                    return jsonify({'success': False, 'error': 'Invalid form data'}), 400
                else:
                    flash('Invalid form data', 'danger')
                    return redirect(url_for('user.saved_properties'))

        file_manager = DatabaseUserManager(db_url)
        success = file_manager.update_property_notes(current_user.email, property_id, notes)
        
        if success:
            print(f"[DEBUG] Updated notes for property ID {property_id} for user {current_user.email}")
            if request.headers.get('Content-Type') == 'application/json':
                return jsonify({'success': True, 'message': 'Notes updated successfully'})
            else:
                flash('Notes updated successfully', 'success')
        else:
            if request.headers.get('Content-Type') == 'application/json':
                return jsonify({'success': False, 'error': 'Property not found or access denied'}), 404
            else:
                flash('Property not found or access denied.', 'danger')
    except Exception as e:
        print(f"Error updating notes: {str(e)}")
        if request.headers.get('Content-Type') == 'application/json':
            return jsonify({'success': False, 'error': str(e)}), 500
        else:
            flash('An error occurred while updating notes. Please try again.', 'danger')

    return redirect(url_for('user.saved_properties'))

@user.route('/toggle_favorite/<property_id>', methods=['POST'])
@login_required
def toggle_favorite(property_id):
    """Toggle favorite status for a saved property"""
    try:
        file_manager = DatabaseUserManager(db_url)
        success = file_manager.toggle_property_favorite(current_user.email, property_id)
        
        if success:
            # Get the updated property to return current favorite status
            properties = file_manager.get_user_properties(current_user.email)
            property_data = next((p for p in properties if p['id'] == property_id), None)
            
            return jsonify({
                'success': True,
                'is_favorite': property_data['is_favorite'] if property_data else False
            })
        else:
            return jsonify({'success': False, 'error': 'Property not found or access denied'}), 404
    except Exception as e:
        print(f"Error toggling favorite: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500

@user.route('/mark_sold/<property_id>', methods=['POST'])
@login_required
def mark_property_as_sold(property_id):
    """Mark a property as sold"""
    try:
        file_manager = DatabaseUserManager(db_url)
        success = file_manager.mark_property_as_sold(current_user.email, property_id)
        
        if success:
            return jsonify({'success': True, 'message': 'Property marked as sold'})
        else:
            return jsonify({'success': False, 'error': 'Property not found or access denied'}), 404
    except Exception as e:
        print(f"Error marking property as sold: {str(e)}")
        return jsonify({'success': False, 'error': str(e)}), 500
