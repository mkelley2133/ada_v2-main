generate_cad_prototype_tool = {
    "name": "generate_cad_prototype",
    "description": "Generates a 3D wireframe prototype based on a user's description. Use this when the user asks to 'visualize', 'prototype', 'create a wireframe', or 'design' something in 3D.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "prompt": {
                "type": "STRING",
                "description": "The user's description of the object to prototype."
            }
        },
        "required": ["prompt"]
    }
}




write_file_tool = {
    "name": "write_file",
    "description": "Writes content to a file at the specified path. Overwrites if exists.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "path": {
                "type": "STRING",
                "description": "The path of the file to write to."
            },
            "content": {
                "type": "STRING",
                "description": "The content to write to the file."
            }
        },
        "required": ["path", "content"]
    }
}

read_directory_tool = {
    "name": "read_directory",
    "description": "Lists the contents of a directory.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "path": {
                "type": "STRING",
                "description": "The path of the directory to list."
            }
        },
        "required": ["path"]
    }
}

read_file_tool = {
    "name": "read_file",
    "description": "Reads the content of a file.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "path": {
                "type": "STRING",
                "description": "The path of the file to read."
            }
        },
        "required": ["path"]
    }
}

move_file_or_folder_tool = {
    "name": "move_file_or_folder",
    "description": "Moves a file or folder from one location to another. Can also be used to rename files/folders.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "source_path": {
                "type": "STRING",
                "description": "The current path of the file or folder to move."
            },
            "destination_path": {
                "type": "STRING",
                "description": "The new path where the file or folder should be moved to."
            }
        },
        "required": ["source_path", "destination_path"]
    }
}

open_application_tool = {
    "name": "open_application",
    "description": "Opens a specified application or program on the system. For browsers, can open specific URLs or perform Google searches.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "application": {
                "type": "STRING",
                "description": "The name of the application to open (e.g., 'chrome', 'firefox', 'notepad', 'calculator')."
            },
            "url": {
                "type": "STRING",
                "description": "Optional URL to open in the browser, or 'search:query' to search Google for 'query'."
            }
        },
        "required": ["application"]
    }
}

control_smart_device_tool = {
    "name": "control_smart_device",
    "description": "Controls smart home devices on your network like lights, switches, plugs, and other IoT devices.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "device_id": {
                "type": "STRING",
                "description": "The ID or name of the device to control (from device discovery)."
            },
            "action": {
                "type": "STRING",
                "description": "The action to perform (e.g., 'on', 'off', 'toggle', 'brightness')."
            },
            "value": {
                "type": "STRING",
                "description": "Optional value for the action (e.g., brightness level 0-100)."
            }
        },
        "required": ["device_id", "action"]
    }
}

get_smart_devices_tool = {
    "name": "get_smart_devices",
    "description": "Gets a list of all discovered smart devices on your network.",
    "parameters": {
        "type": "OBJECT",
        "properties": {},
        "required": []
    }
}

scan_network_devices_tool = {
    "name": "scan_network_devices",
    "description": "Scans your local network for smart devices and IoT gadgets.",
    "parameters": {
        "type": "OBJECT",
        "properties": {},
        "required": []
    }
}

add_smart_device_tool = {
    "name": "add_smart_device",
    "description": "Adds a discovered device to the managed devices list for control.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "device_id": {
                "type": "STRING",
                "description": "The ID of the discovered device to add for management."
            }
        },
        "required": ["device_id"]
    }
}

add_manual_device_tool = {
    "name": "add_manual_device",
    "description": "Manually add a smart device by specifying its IP address, type, and name. Useful for devices not found by automatic scanning or on different networks.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "ip": {
                "type": "STRING",
                "description": "The IP address of the device to add."
            },
            "device_type": {
                "type": "STRING",
                "description": "The type of device: 'streaming_device', 'smart_speaker', 'smart_bulb', 'smart_plug', etc."
            },
            "name": {
                "type": "STRING",
                "description": "A friendly name for the device."
            },
            "model": {
                "type": "STRING",
                "description": "Optional: The model name of the device."
            }
        },
        "required": ["ip", "device_type", "name"]
    }
}

add_scan_subnet_tool = {
    "name": "add_scan_subnet",
    "description": "Add an additional subnet to scan for smart devices. Useful for networks with multiple subnets or guest networks.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "subnet": {
                "type": "STRING",
                "description": "The subnet to add in CIDR notation (e.g., '10.148.80.0/22' or '192.168.1.0/24')."
            }
        },
        "required": ["subnet"]
    }
}

control_adb_device_tool = {
    "name": "control_adb_device",
    "description": "Control an Android device (like Fire TV) using ADB commands over the network.",
    "parameters": {
        "type": "OBJECT",
        "properties": {
            "device_ip": {
                "type": "STRING",
                "description": "The IP address of the Android device to control."
            },
            "command": {
                "type": "STRING",
                "description": "The ADB command to execute. Options: power, home, back, enter, up, down, left, right, volume_up, volume_down, volume_mute, netflix, youtube, prime_video, hulu, disney_plus, hbo_max, spotify."
            }
        },
        "required": ["device_ip", "command"]
    }
}

tools_list = [{"function_declarations": [
    generate_cad_prototype_tool,
    write_file_tool,
    read_directory_tool,
    read_file_tool,
    move_file_or_folder_tool,
    open_application_tool,
    control_smart_device_tool,
    get_smart_devices_tool,
    scan_network_devices_tool,
    add_smart_device_tool,
    add_manual_device_tool,
    add_scan_subnet_tool,
    control_adb_device_tool
]}]


