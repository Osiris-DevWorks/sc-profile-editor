"""
XML exporter for saving modified Star Citizen control profiles
"""

import xml.etree.ElementTree as ET
from xml.dom import minidom
import sys
import os
import logging
from typing import Optional

# Add parent directory to path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from models.profile_model import ControlProfile, ActionBinding

logger = logging.getLogger(__name__)


class XMLExporter:
    """Export modified control profiles to Star Citizen XML format"""

    def __init__(self, original_xml_path: str):
        """
        Initialize exporter with original XML path

        Args:
            original_xml_path: Path to the original XML file (to preserve structure)
        """
        self.original_xml_path = original_xml_path
        self.tree = None
        self.root = None

    def export(self, profile: ControlProfile, output_path: str) -> bool:
        """
        Export modified profile to XML file

        Args:
            profile: Modified ControlProfile object
            output_path: Path where to save the modified XML

        Returns:
            True if successful, False otherwise
        """
        try:
            # Load original XML to preserve structure
            self.tree = ET.parse(self.original_xml_path)
            self.root = self.tree.getroot()

            # Update profile name if changed
            if profile.profile_name:
                self.root.set('profileName', profile.profile_name)

                # Also update in CustomisationUIHeader
                header = self.root.find('CustomisationUIHeader')
                if header is not None:
                    header.set('label', profile.profile_name)

            # Update devices in CustomisationUIHeader
            self.update_devices(profile)

            # Record each joystick's Product in its <options> line
            self.update_device_options(profile)

            # Update all rebind elements with modified bindings
            self.update_bindings(profile)

            # Write to output file with proper formatting
            self.write_formatted_xml(output_path)

            logger.info(f"Successfully exported profile to: {output_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to export profile: {e}", exc_info=True)
            return False

    def update_devices(self, profile: ControlProfile):
        """
        Update devices in CustomisationUIHeader to match profile.devices
        This ensures newly detected joystick devices are saved to the XML
        """
        try:
            header = self.root.find('CustomisationUIHeader')
            if header is None:
                logger.debug("CustomisationUIHeader not found, skipping device update")
                return

            # Find existing devices element
            devices_elem = header.find('devices')
            if devices_elem is None:
                # SC's bundled presets spell it <Devices>
                devices_elem = header.find('Devices')
            if devices_elem is None:
                # Create devices element if it doesn't exist
                devices_elem = ET.Element('devices')
                # Insert after label but before categories (typical order)
                header_children = list(header)
                insert_idx = 0
                for i, child in enumerate(header_children):
                    if child.tag in ('label', 'description', 'image'):
                        insert_idx = i + 1
                    else:
                        break
                header.insert(insert_idx, devices_elem)
                logger.debug("Created new devices element in CustomisationUIHeader")
            else:
                # Clear existing device elements
                for device_elem in list(devices_elem):
                    devices_elem.remove(device_elem)
                logger.debug("Cleared existing device elements")

            # Add devices from profile.devices
            for device in profile.devices:
                device_elem = ET.SubElement(devices_elem, device.device_type)
                device_elem.set('instance', str(device.instance))
                if device.product_id:
                    device_elem.set('Product', device.product_id)

            logger.info(f"Updated devices in CustomisationUIHeader: {len(profile.devices)} devices")

        except Exception as e:
            logger.warning(f"Error updating devices in CustomisationUIHeader: {e}")
            # Continue export anyway - device update is not critical

    def update_device_options(self, profile: ControlProfile):
        """
        Write each joystick's Product string to its top-level <options> line.

        SC (and our parser) read a stick's identity only from
        <options type="joystick" instance="N" Product="Name {GUID}">. A
        profile that started as a preset or blank has no such line, so
        without this the device chosen in the app is lost on save and the
        profile reloads as an anonymous "Joystick N".
        """
        try:
            options_elems = self.root.findall('options')
            for device in profile.devices:
                if device.device_type != 'joystick':
                    continue
                match = None
                for elem in options_elems:
                    try:
                        inst = int(elem.get('instance', 1))
                    except ValueError:
                        continue
                    if elem.get('type') == 'joystick' and inst == device.instance:
                        match = elem
                        break
                if not device.product_id:
                    # The slot was cleared, or now holds a different stick
                    # whose ID isn't known: drop the old stick's Product so
                    # it doesn't come back in this slot on reload. A slot
                    # still naming the same stick keeps its line.
                    old = match.get('Product', '') if match is not None else ''
                    old_name = old.split('{')[0].strip()
                    if old and device.product_name and old_name == device.product_name.strip():
                        continue
                    if match is not None and 'Product' in match.attrib:
                        del match.attrib['Product']
                        logger.info(f"Removed stale Product from js{device.instance} <options>")
                    continue
                if match is not None:
                    match.set('Product', device.product_id)
                    continue

                new_elem = ET.Element('options')
                new_elem.set('type', 'joystick')
                new_elem.set('instance', str(device.instance))
                new_elem.set('Product', device.product_id)
                # Keep the options block together: after the last <options>,
                # else right after the header.
                children = list(self.root)
                insert_at = 0
                for i, child in enumerate(children):
                    if child.tag in ('options', 'CustomisationUIHeader'):
                        insert_at = i + 1
                self.root.insert(insert_at, new_elem)
                options_elems.append(new_elem)
                logger.info(f"Added <options> line for js{device.instance}: {device.product_id}")
        except Exception as e:
            logger.warning(f"Error updating device options: {e}")

    def update_bindings(self, profile: ControlProfile):
        """Update all rebind elements in the XML tree"""

        # Create a lookup map for quick access to modified bindings
        # Key: (action_map_name, action_name) -> ActionBinding
        binding_map = {}

        # Debug: Count all bindings in profile
        total_bindings = sum(len(am.actions) for am in profile.action_maps)
        logger.info(f"EXPORT DEBUG: Starting update_bindings with {total_bindings} total bindings in profile")

        for action_map in profile.action_maps:
            for binding in action_map.actions:
                key = (action_map.name, binding.action_name)
                # Store all bindings with this key (support for multiple bindings per action)
                if key not in binding_map:
                    binding_map[key] = []
                binding_map[key].append(binding)
                # Debug: Log all mouse5 bindings
                if "mouse5" in binding.input_code:
                    logger.info(f"EXPORT DEBUG: Found mouse5 binding: {binding.action_name} in {action_map.name} -> {binding.input_code}")
                # Debug: Log all shift+equals bindings
                if "lshift+equals" in binding.input_code or "rshift+equals" in binding.input_code:
                    logger.info(f"EXPORT DEBUG: Found shift+equals binding: {binding.action_name} in {action_map.name} -> {binding.input_code}")

        # Debug: Log emote_salute if found
        emote_key = None
        emote_found = False
        for key in binding_map:
            if key[1] == 'emote_salute':
                emote_key = key
                emote_found = True
                logger.info(f"EXPORT DEBUG: Found emote_salute in binding_map: key={key}, bindings={[(b.action_name, b.input_code) for b in binding_map[key]]}")
                break
        if not emote_found:
            logger.info("EXPORT DEBUG: emote_salute NOT found in binding_map!")

        # Track which (action_map_name, action_name) pairs have been processed
        processed_keys = set()

        # Iterate through XML and update matching bindings
        for actionmap_elem in self.root.findall('.//actionmap'):
            map_name = actionmap_elem.get('name', '')

            # Find ALL actions with this name in the actionmap (may have duplicates from overlay)
            action_elems = actionmap_elem.findall('action')

            # FIRST PASS: Remove duplicate action elements (keep only first occurrence of each action name)
            action_names_seen = set()
            for action_elem in list(action_elems):
                action_name = action_elem.get('name', '')
                if action_name in action_names_seen:
                    # This is a duplicate action element - remove it
                    logger.warning(f"Found and removing duplicate action element: {map_name}.{action_name}")
                    actionmap_elem.remove(action_elem)
                else:
                    action_names_seen.add(action_name)

            # SECOND PASS: Update bindings in the remaining (unique) action elements
            action_elems = actionmap_elem.findall('action')
            for action_elem in action_elems:
                action_name = action_elem.get('name', '')
                key = (map_name, action_name)

                # Skip if we've already processed this action in this actionmap
                if key in processed_keys:
                    continue

                # Check if we have modified bindings for this action
                if key not in binding_map:
                    continue

                modified_bindings = binding_map[key]
                # Debug: Log if this is a mouse5 action
                if any("mouse5" in b.input_code for b in modified_bindings):
                    logger.info(f"EXPORT DEBUG: Found mouse5 in XML at {map_name}.{action_name}")

                # Debug log for emote_salute
                if action_name == 'emote_salute':
                    logger.info(f"EXPORT DEBUG: Found emote_salute in XML at {map_name}, modified_bindings={[(b.action_name, b.input_code) for b in modified_bindings]}")
                    old_bindings = [r.get('input') for r in action_elem.findall('rebind')]
                    logger.info(f"EXPORT DEBUG: Old bindings before clear: {old_bindings}")

                # Clear existing rebind elements
                for rebind_elem in list(action_elem.findall('rebind')):
                    action_elem.remove(rebind_elem)

                # Add updated rebind elements (skip empty ones)
                for binding in modified_bindings:
                    # Skip empty/unmapped bindings
                    if not binding.input_code or binding.input_code.rstrip().endswith('_'):
                        logger.debug(f"EXPORT DEBUG: Skipping empty/unbound binding: {binding.action_name} -> {repr(binding.input_code)}")
                        continue

                    # Debug: Log all mouse5 bindings being written
                    if "mouse5" in binding.input_code:
                        logger.info(f"EXPORT DEBUG: Writing mouse5 binding to XML: {binding.action_name} -> {binding.input_code}")
                    # Debug: Log all shift+equals bindings being written
                    if "lshift+equals" in binding.input_code or "rshift+equals" in binding.input_code:
                        logger.info(f"EXPORT DEBUG: Writing shift+equals binding to XML: {binding.action_name} -> {binding.input_code}")

                    rebind_elem = ET.SubElement(action_elem, 'rebind')
                    rebind_elem.set('input', binding.input_code)

                    # Add activation mode if specified
                    if binding.activation_mode:
                        rebind_elem.set('activationMode', binding.activation_mode)

                    # Debug log for emote_salute
                    if action_name == 'emote_salute':
                        logger.info(f"EXPORT DEBUG: Set emote_salute rebind to: {binding.input_code}")
                        new_bindings = [r.get('input') for r in action_elem.findall('rebind')]
                        logger.info(f"EXPORT DEBUG: New bindings after update: {new_bindings}")

                processed_keys.add(key)
                logger.debug(f"Updated binding: {map_name}.{action_name} -> {[b.input_code for b in modified_bindings if b.input_code and not b.input_code.rstrip().endswith('_')]}")

        # Handle bindings that weren't found in the XML (create missing actions)
        for (map_name, action_name), bindings in binding_map.items():
            key = (map_name, action_name)
            if key in processed_keys:
                continue  # Already processed

            # This binding exists in the profile but not in the source XML
            # We need to find the actionmap in the XML and add the action
            logger.info(f"EXPORT DEBUG: Binding {action_name} in {map_name} not found in XML, creating it")

            # Find the actionmap in the XML
            actionmap_elem = None
            for am_elem in self.root.findall('.//actionmap'):
                if am_elem.get('name', '') == map_name:
                    actionmap_elem = am_elem
                    break

            if not actionmap_elem:
                # Actionmap doesn't exist in XML - create it
                # This happens when bindings are for actionmaps in the template but not in the source file
                logger.info(f"EXPORT DEBUG: Actionmap {map_name} not found in XML, creating it")
                actionmap_elem = ET.SubElement(self.root, 'actionmap')
                actionmap_elem.set('name', map_name)
                logger.info(f"EXPORT DEBUG: Created new actionmap {map_name} in XML")

            # Create new action element
            action_elem = ET.SubElement(actionmap_elem, 'action')
            action_elem.set('name', action_name)
            logger.info(f"EXPORT DEBUG: Created new action element for {action_name} in {map_name}")

            # Add rebind elements for this binding
            for binding in bindings:
                # Skip empty/unmapped bindings
                if not binding.input_code or binding.input_code.rstrip().endswith('_'):
                    logger.debug(f"EXPORT DEBUG: Skipping empty binding for {action_name}: {repr(binding.input_code)}")
                    continue

                logger.info(f"EXPORT DEBUG: Adding binding to new action {action_name}: {binding.input_code}")
                rebind_elem = ET.SubElement(action_elem, 'rebind')
                rebind_elem.set('input', binding.input_code)

                if binding.activation_mode:
                    rebind_elem.set('activationMode', binding.activation_mode)

        # Remove duplicate actions from XML, but KEEP all actions (bound and unbound)
        # This allows users to bind actions through the game interface if they wish
        for actionmap_elem in self.root.findall('.//actionmap'):
            map_name = actionmap_elem.get('name', '')
            # Track which action names we've seen in this actionmap
            seen_actions = {}
            actions_to_remove = []

            for action_elem in actionmap_elem.findall('action'):
                action_name = action_elem.get('name', '')

                # Check if action has any non-empty bindings
                rebinds = action_elem.findall('rebind')
                has_binding = any(r.get('input', '').strip() and not r.get('input', '').rstrip().endswith('_') for r in rebinds)

                # Get the actual binding input code if it exists
                binding_input = None
                if has_binding:
                    for r in rebinds:
                        inp = r.get('input', '')
                        if inp.strip() and not inp.rstrip().endswith('_'):
                            binding_input = inp
                            break

                # Handle duplicates - keep the one with binding if available, otherwise keep first
                if action_name in seen_actions:
                    # Duplicate action found
                    prev_elem, prev_has_binding, prev_binding = seen_actions[action_name]

                    if has_binding and not prev_has_binding:
                        # Current has binding, previous doesn't - remove previous, keep current
                        actions_to_remove.append(prev_elem)
                        seen_actions[action_name] = (action_elem, has_binding, binding_input)
                        logger.debug(f"Removing duplicate action: {map_name}.{action_name}, keeping bound version")
                    else:
                        # Previous has binding or both are same - keep previous, remove current
                        actions_to_remove.append(action_elem)
                        logger.debug(f"Removing duplicate action: {map_name}.{action_name}, keeping first occurrence")
                else:
                    # First occurrence of this action - keep it regardless of binding status
                    # This ensures all actions are available to the game even if unbound
                    seen_actions[action_name] = (action_elem, has_binding, binding_input)

            # Remove marked actions (only duplicates, not unbound actions)
            for action_elem in actions_to_remove:
                actionmap_elem.remove(action_elem)

    def write_formatted_xml(self, output_path: str):
        """Write XML with proper formatting and indentation"""

        # Convert ElementTree to string
        xml_string = ET.tostring(self.root, encoding='unicode')

        # Pretty print with minidom
        dom = minidom.parseString(xml_string)
        pretty_xml = dom.toprettyxml(indent=' ', encoding='utf-8')

        # Remove extra blank lines that minidom adds
        lines = pretty_xml.decode('utf-8').split('\n')
        non_empty_lines = [line for line in lines if line.strip()]

        # Write to file
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write('\n'.join(non_empty_lines))

    @staticmethod
    def create_new_profile(profile: ControlProfile, output_path: str,
                          version: str = "1", options_version: str = "2",
                          rebind_version: str = "2") -> bool:
        """
        Create a new XML profile from scratch (not from an existing file)

        Args:
            profile: ControlProfile object
            output_path: Path where to save the XML
            version: ActionMaps version
            options_version: Options version
            rebind_version: Rebind version

        Returns:
            True if successful, False otherwise
        """
        try:
            # Create root element
            root = ET.Element('ActionMaps')
            root.set('version', version)
            root.set('optionsVersion', options_version)
            root.set('rebindVersion', rebind_version)
            root.set('profileName', profile.profile_name)

            # Create CustomisationUIHeader
            header = ET.SubElement(root, 'CustomisationUIHeader')
            header.set('label', profile.profile_name)
            header.set('description', '')
            header.set('image', '')

            # Add devices
            devices_elem = ET.SubElement(header, 'devices')
            for device in profile.devices:
                device_elem = ET.SubElement(devices_elem, device.device_type)
                device_elem.set('instance', str(device.instance))

            # Add categories
            if profile.categories:
                categories_elem = ET.SubElement(header, 'categories')
                for category in profile.categories:
                    category_elem = ET.SubElement(categories_elem, 'category')
                    category_elem.set('label', category)

            # Add device options
            for device in profile.devices:
                if device.product_id:
                    options_elem = ET.SubElement(root, 'options')
                    options_elem.set('type', device.device_type)
                    options_elem.set('instance', str(device.instance))
                    options_elem.set('Product', device.product_id)

            # Add modifiers (empty for now)
            ET.SubElement(root, 'modifiers')

            # Add action maps and bindings
            for action_map in profile.action_maps:
                actionmap_elem = ET.SubElement(root, 'actionmap')
                actionmap_elem.set('name', action_map.name)

                # Group bindings by action name
                from collections import defaultdict
                actions_dict = defaultdict(list)

                for binding in action_map.actions:
                    actions_dict[binding.action_name].append(binding)

                # Create action elements
                for action_name, bindings in actions_dict.items():
                    action_elem = ET.SubElement(actionmap_elem, 'action')
                    action_elem.set('name', action_name)

                    # Add rebind elements
                    for binding in bindings:
                        rebind_elem = ET.SubElement(action_elem, 'rebind')
                        rebind_elem.set('input', binding.input_code)

                        if binding.activation_mode:
                            rebind_elem.set('activationMode', binding.activation_mode)

            # Write formatted XML
            xml_string = ET.tostring(root, encoding='unicode')
            dom = minidom.parseString(xml_string)
            pretty_xml = dom.toprettyxml(indent=' ', encoding='utf-8')

            # Remove extra blank lines
            lines = pretty_xml.decode('utf-8').split('\n')
            non_empty_lines = [line for line in lines if line.strip()]

            # Write to file
            with open(output_path, 'w', encoding='utf-8') as f:
                f.write('\n'.join(non_empty_lines))

            logger.info(f"Successfully created new profile: {output_path}")
            return True

        except Exception as e:
            logger.error(f"Failed to create new profile: {e}", exc_info=True)
            return False


def _is_valid_star_citizen_profile_structure(xml_path: str) -> bool:
    """
    Check if XML file has a valid Star Citizen profile structure
    Valid structure has ActionMaps as root with CustomisationUIHeader child
    Invalid structure has ActionProfiles wrapper or other non-standard layouts

    Returns:
        True if structure is valid, False otherwise
    """
    try:
        tree = ET.parse(xml_path)
        root = tree.getroot()

        # Star Citizen profiles have ActionMaps as root
        if root.tag != 'ActionMaps':
            logger.warning(f"Invalid root element: {root.tag} (expected ActionMaps)")
            return False

        # Should have CustomisationUIHeader child
        if root.find('CustomisationUIHeader') is None:
            logger.warning("Missing CustomisationUIHeader element")
            return False

        # Should NOT have ActionProfiles wrapper (that's invalid for SC)
        if root.find('ActionProfiles') is not None:
            logger.warning("Invalid structure: found ActionProfiles wrapper (preset format)")
            return False

        return True
    except Exception as e:
        logger.error(f"Error validating XML structure: {e}")
        return False


def export_profile(profile: ControlProfile, original_xml_path: str,
                  output_path: str) -> bool:
    """
    Convenience function to export a modified profile

    Args:
        profile: Modified ControlProfile object
        original_xml_path: Path to original XML (for structure preservation)
        output_path: Path where to save the modified XML

    Returns:
        True if successful, False otherwise
    """
    # Check if source XML has valid Star Citizen structure
    # If not (e.g., preset format with ActionProfiles wrapper), create new profile instead
    if not _is_valid_star_citizen_profile_structure(original_xml_path):
        logger.info(f"Source XML has invalid Star Citizen structure, creating new profile instead")
        return XMLExporter.create_new_profile(profile, output_path)

    exporter = XMLExporter(original_xml_path)
    return exporter.export(profile, output_path)
