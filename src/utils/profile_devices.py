"""
Tie a profile's joystick slots (js1, js2, ...) to real devices.

Presets, blank profiles and many saved layouts declare joysticks with no
<options Product="..."> line, so the profile only knows "Joystick 1" and
"Joystick 2". Without a device name nothing else works: Device View can't
pick a template or find the slot's bindings, Check Profile shows the slot as
empty, and the disconnected-device warning lists "Joystick 1". These helpers
fill those slots from the Config tab's js mapping (or the connected sticks),
so the profile carries the device identity and the next save writes it.

Pure functions over the profile model; no Qt.
"""

import logging
import os
import sys
from typing import Dict, List, Optional, Tuple

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from models.profile_model import ControlProfile, Device
from utils.directinput_guid import make_di_product_guid, parse_di_product_guid

logger = logging.getLogger(__name__)


def make_product_string(name: str, vid_pid: Optional[Tuple[int, int]]) -> Optional[str]:
    """The SC Product string ("Name {GUID}") for a device, or None without a VID/PID."""
    if not vid_pid:
        return None
    try:
        return f"{name} {make_di_product_guid(int(vid_pid[0]), int(vid_pid[1]))}"
    except (ValueError, TypeError):
        return None


def _joysticks(profile: ControlProfile) -> List[Device]:
    return [d for d in profile.devices if d.device_type == 'joystick']


def _slot_number(js_label: str) -> Optional[int]:
    try:
        return int(str(js_label).lower().replace('js', ''))
    except ValueError:
        return None


def _wanted_slots(mapping: Optional[Dict], connected: Optional[List[dict]]) -> Dict[int, dict]:
    """
    {slot: {"name", "vid_pid"}} for the device each js slot should hold.

    The Config tab mapping wins. Its VID/PID comes from the connected stick
    of that name when there is one, else from what the mapping stored.
    """
    connected_sticks = [d for d in (connected or []) if d.get('type') == 'joystick' and d.get('name')]
    by_name = {d['name']: d for d in connected_sticks}

    wanted = {}
    for js_label, entry in (mapping or {}).items():
        slot = _slot_number(js_label)
        if slot is None or not entry:
            continue
        name = entry.get('name') if isinstance(entry, dict) else entry
        if not name:
            continue
        vid_pid = None
        if name in by_name and by_name[name].get('vid_pid'):
            vid_pid = tuple(by_name[name]['vid_pid'])
        elif isinstance(entry, dict) and entry.get('vid_pid'):
            vid_pid = tuple(entry['vid_pid'])
        wanted[slot] = {'name': name, 'vid_pid': vid_pid}
    return wanted


def _set_identity(device: Device, name: str, vid_pid: Optional[Tuple[int, int]]):
    device.product_name = name
    device.vid_pid = tuple(vid_pid) if vid_pid else None
    device.product_id = make_product_string(name, device.vid_pid)


def _already_named(profile: ControlProfile, name: str, skip: Device = None) -> bool:
    return any(d is not skip and d.product_name == name for d in _joysticks(profile))


def name_unnamed_joystick_slots(profile: ControlProfile,
                                mapping: Optional[Dict] = None,
                                connected: Optional[List[dict]] = None) -> List[str]:
    """
    Give every joystick slot that has no device name the device that belongs there.

    Each unnamed jsN takes the Config tab's jsN device. With no mapping for the
    slot, it is named only when there is no doubt: the profile has one joystick
    slot and one stick is connected. Detection order (pygame's) says nothing
    about which stick a preset meant for js1, so it is never used to guess.
    A device already named in another slot is never copied into a second one.
    Named slots are left alone.

    Returns a description of each slot that was filled, e.g. "js1 = X-56 Stick".
    """
    if profile is None:
        return []
    wanted = _wanted_slots(mapping, connected)
    connected_sticks = [d for d in (connected or [])
                        if d.get('type') == 'joystick' and d.get('name')]
    only_stick = connected_sticks[0] if (len(connected_sticks) == 1
                                         and len(_joysticks(profile)) == 1) else None

    filled = []
    for device in sorted(_joysticks(profile), key=lambda d: d.instance):
        if device.product_name:
            continue
        target = wanted.get(device.instance)
        if target is None and only_stick is not None:
            # Skip a stick the mapping has pinned to some other slot.
            if any(w['name'] == only_stick['name'] for w in wanted.values()):
                continue
            target = {'name': only_stick['name'],
                      'vid_pid': tuple(only_stick['vid_pid']) if only_stick.get('vid_pid') else None}
        if target is None or _already_named(profile, target['name'], skip=device):
            continue
        _set_identity(device, target['name'], target['vid_pid'])
        filled.append(f"js{device.instance} = {target['name']}")
        logger.info(f"Named unnamed profile slot js{device.instance} as {target['name']} "
                    f"(vid_pid={device.vid_pid})")
    return filled


def apply_slot_mapping(profile: ControlProfile,
                       mapping: Optional[Dict],
                       connected: Optional[List[dict]] = None) -> List[str]:
    """
    Make the profile's joystick slots match the Config tab's js mapping.

    For each mapped jsN the profile's jsN becomes that device (added if the
    profile has no jsN). A device that the mapping moved to another slot is
    taken off its old slot, which keeps its bindings but loses its name, so
    two slots never claim the same stick. Bindings are not moved.

    Returns a description of each slot that changed.
    """
    if profile is None:
        return []
    wanted = _wanted_slots(mapping, connected)
    changes = []
    for slot in sorted(wanted):
        target = wanted[slot]
        name, vid_pid = target['name'], target['vid_pid']
        device = next((d for d in _joysticks(profile) if d.instance == slot), None)
        if device is not None and device.product_name == name:
            if vid_pid and (not device.vid_pid or not device.product_id):
                _set_identity(device, name, vid_pid)
            continue

        # Clear the same device from any other slot it held.
        for other in _joysticks(profile):
            if other.instance != slot and other.product_name == name and other.instance not in wanted:
                other.product_name = None
                other.product_id = None
                other.vid_pid = None

        if device is None:
            device = Device(device_type='joystick', instance=slot)
            profile.devices.append(device)
        _set_identity(device, name, vid_pid)
        changes.append(f"js{slot} = {name}")
        logger.info(f"Profile slot js{slot} set to {name} from the Config tab mapping")
    return changes


def template_product_string(template_name: str, product_ids: Optional[List[str]]) -> Tuple[Optional[str], Optional[Tuple[int, int]]]:
    """Product string and VID/PID for a device template, from its registry product_ids."""
    for pid in product_ids or []:
        bare = str(pid).strip().strip('{}')
        vid_pid = parse_di_product_guid('{' + bare + '}')
        if vid_pid:
            return make_product_string(template_name, vid_pid), vid_pid
    return None, None
