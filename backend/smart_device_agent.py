#!/usr/bin/env python3
"""
Smart Device Agent for Alfred - Network Device Discovery and Control
"""

import os
import asyncio
import json
import socket
import ipaddress
import subprocess
import platform
from datetime import datetime, timedelta
from dotenv import load_dotenv
import aiohttp

load_dotenv()

class SmartDeviceAgent:
    def __init__(self, on_status=None):
        self.on_status = on_status
        self.devices = []
        self.discovered_devices = []
        self.managed_devices = []
        self.last_scan = None
        self.last_refresh = None
        self.additional_subnets = []  # Additional subnets to scan
        self.scan_interval = timedelta(minutes=30)
        self.refresh_interval = timedelta(minutes=30)
        self.network_range = None

    def get_network_info(self):
        """Get network information including name and IP"""
        try:
            # Get local IP
            local_ip = self.get_local_ip()

            # Try to get network name on Windows
            network_name = "Unknown Network"
            try:
                if platform.system() == "Windows":
                    # Use netsh to get network info
                    result = subprocess.run(['netsh', 'wlan', 'show', 'interfaces'],
                                          capture_output=True, text=True, timeout=5)
                    if result.returncode == 0:
                        for line in result.stdout.split('\n'):
                            if 'SSID' in line and 'BSSID' not in line:
                                parts = line.split(':')
                                if len(parts) > 1:
                                    network_name = parts[1].strip()
                                    break
                else:
                    # For other systems, try hostname
                    network_name = socket.gethostname()
            except:
                network_name = "Local Network"

            return {
                'ip': local_ip,
                'network_name': network_name,
                'network_range': self.get_network_range()
            }
        except Exception as e:
            print(f"[SmartDevice] Failed to get network info: {e}")
            return {
                'ip': '192.168.1.1',
                'network_name': 'Unknown Network',
                'network_range': ipaddress.ip_network("192.168.1.0/24")
            }

    def get_local_ip(self):
        """Get the local IP address of this machine"""
        try:
            # Create a socket to get local IP
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            s.connect(("8.8.8.8", 80))
            local_ip = s.getsockname()[0]
            s.close()
            return local_ip
        except:
            return "192.168.1.1"  # Fallback

    def get_network_range(self):
        """Calculate the network range for scanning"""
        try:
            local_ip = self.get_local_ip()
            ip_obj = ipaddress.ip_address(local_ip)
            network = ipaddress.ip_network(f"{local_ip}/24", strict=False)
            return network
        except:
            return ipaddress.ip_network("192.168.1.0/24")

    async def scan_network_devices(self, force_scan=False):
        """Scan the local network for smart devices"""
        now = datetime.now()

        if not force_scan and self.last_scan and (now - self.last_scan) < self.scan_interval:
            print(f"[SmartDevice] Using cached scan results ({len(self.discovered_devices)} devices)")
            return self.discovered_devices

        # Get network information
        network_info = self.get_network_info()
        print(f"[SmartDevice] Scanning network: {network_info['network_name']} ({network_info['ip']})")
        print("[SmartDevice] Looking for: Fire TV, Echo Dot, Smart Bulbs, and other IoT devices...")

        if not self.network_range:
            self.network_range = network_info['network_range']

        discovered_devices = []

        # TP-Link device discovery (Kasa protocol) - for smart bulbs
        kasa_devices = await self._scan_kasa_devices()
        discovered_devices.extend(kasa_devices)

        # Philips Hue bridge discovery - for smart bulbs
        hue_devices = await self._scan_hue_devices()
        discovered_devices.extend(hue_devices)

        # Amazon device discovery (Fire TV, Echo Dot)
        amazon_devices = await self._scan_amazon_devices()
        discovered_devices.extend(amazon_devices)

        # Generic device discovery with enhanced detection
        network_devices = await self._scan_network_hosts_enhanced()
        discovered_devices.extend(network_devices)

        self.discovered_devices = discovered_devices
        self.last_scan = now

        print(f"[SmartDevice] Network scan complete - found {len(discovered_devices)} potential devices on '{network_info['network_name']}'")
        return discovered_devices

    async def _scan_kasa_devices(self):
        """Scan for TP-Link Kasa devices (smart bulbs, plugs, etc.)"""
        devices = []
        try:
            # Import kasa library if available
            try:
                from kasa import Discover
                print("[SmartDevice] Scanning for TP-Link Kasa devices (smart bulbs, plugs) on all subnets...")

                # Try UDP discovery on multiple attempts
                for attempt in range(2):  # Try twice for reliability
                    try:
                        print(f"[SmartDevice] Discovery attempt {attempt + 1}/2...")
                        discovered = await Discover.discover(timeout=8)  # Longer timeout

                        for addr, device in discovered.items():
                            # Determine device type more accurately
                            model_lower = device.model.lower()
                            if 'bulb' in model_lower or 'light' in model_lower:
                                device_type = 'smart_bulb'
                                device_name = device.alias or f"Smart Bulb ({addr})"
                            elif 'plug' in model_lower or 'socket' in model_lower:
                                device_type = 'smart_plug'
                                device_name = device.alias or f"Smart Plug ({addr})"
                            elif 'switch' in model_lower:
                                device_type = 'smart_switch'
                                device_name = device.alias or f"Smart Switch ({addr})"
                            else:
                                device_type = 'smart_device'
                                device_name = device.alias or f"TP-Link Device ({addr})"

                            devices.append({
                                'id': f"kasa_{device.mac.replace(':', '')}",
                                'name': device_name,
                                'ip': addr,
                                'type': device_type,
                                'model': device.model,
                                'protocol': 'kasa',
                                'mac': device.mac,
                                'status': 'discovered'
                            })

                        if devices:  # If we found devices, don't retry
                            break

                    except Exception as e:
                        print(f"[SmartDevice] Kasa discovery attempt {attempt + 1} failed: {e}")
                        continue

                print(f"[SmartDevice] Found {len(devices)} Kasa devices")

                # If no devices found, try manual port scanning for common Kasa ports
                if not devices:
                    print("[SmartDevice] No devices via UDP discovery, trying manual port scan...")
                    manual_devices = await self._scan_kasa_ports()
                    devices.extend(manual_devices)

            except ImportError:
                print("[SmartDevice] Kasa library not available - trying manual port scan...")
                # Fallback to manual port scanning
                manual_devices = await self._scan_kasa_ports()
                devices.extend(manual_devices)

        except Exception as e:
            print(f"[SmartDevice] Kasa scan failed: {e}")
            import traceback
            traceback.print_exc()

        return devices

    async def _scan_kasa_ports(self):
        """Manual port scanning for Kasa devices across all subnets"""
        devices = []
        try:
            print("[SmartDevice] Scanning for Kasa devices via port detection on all subnets...")

            # Common Kasa device ports
            kasa_ports = [9999, 1040]  # TP-Link smart device ports

            local_ip = self.get_local_ip()
            all_subnets = self.get_all_subnets_to_scan()

            print(f"[SmartDevice] Port scanning subnets: {', '.join(all_subnets)}")

            for subnet_cidr in all_subnets:
                try:
                    network = ipaddress.ip_network(subnet_cidr, strict=False)
                    subnet_tasks = []

                    # Scan subnet for Kasa devices (limit to avoid overwhelming network)
                    for i in range(1, min(30, network.num_addresses - 1)):  # Scan first 30 hosts per subnet
                        host_ip = str(network.network_address + i)
                        if host_ip != local_ip:
                            for port in kasa_ports:
                                subnet_tasks.append(self._check_kasa_port(host_ip, port))

                    # Add subnet tasks to main tasks list
                    scan_tasks.extend(subnet_tasks)

                except Exception as e:
                    print(f"[SmartDevice] Failed to prepare scan for subnet {subnet_cidr}: {e}")

            # Limit total concurrency
            semaphore = asyncio.Semaphore(20)
            async def scan_with_semaphore(task_func):
                async with semaphore:
                    return await task_func

            # Run scans concurrently (limit concurrency)
            semaphore = asyncio.Semaphore(20)
            async def scan_with_semaphore(ip, port):
                async with semaphore:
                    return await self._check_kasa_port(ip, port)

            # Create and run tasks properly (scan fewer hosts for faster results)
            tasks = []
            for i in range(1, min(30, network.num_addresses - 1)):  # Reduced from 100 to 30
                host_ip = str(network.network_address + i)
                if host_ip != self.get_local_ip():
                    for port in kasa_ports:
                        tasks.append(scan_with_semaphore(host_ip, port))

            results = await asyncio.gather(*tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, dict):
                    devices.append(result)

            print(f"[SmartDevice] Found {len(devices)} devices via port scanning")

        except Exception as e:
            print(f"[SmartDevice] Kasa port scan failed: {e}")

        return devices

    async def _check_kasa_port(self, ip, port):
        """Check if a specific IP/port combination has a Kasa device"""
        try:
            # Try to connect to the port
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(ip, port),
                timeout=1.0
            )
            writer.close()
            await writer.wait_closed()

            return {
                'id': f"kasa_manual_{ip.replace('.', '_')}_{port}",
                'name': f"TP-Link Device ({ip}:{port})",
                'ip': ip,
                'type': 'smart_device',  # Will be refined when device is added
                'model': f'Kasa Device (Port {port})',
                'protocol': 'kasa',
                'ports': [port],
                'status': 'active'
            }

        except:
            return None

    async def _scan_hue_devices(self):
        """Scan for Philips Hue bridges"""
        devices = []
        try:
            # Try to discover Hue bridges
            print("[SmartDevice] Scanning for Philips Hue bridges...")

            # Common Hue bridge discovery
            import aiohttp
            async with aiohttp.ClientSession() as session:
                try:
                    # Try the Philips Hue discovery service
                    async with session.get('https://discovery.meethue.com/') as response:
                        if response.status == 200:
                            bridges = await response.json()
                            for bridge in bridges:
                                devices.append({
                                    'id': f"hue_{bridge['id']}",
                                    'name': f"Philips Hue Bridge ({bridge['internalipaddress']})",
                                    'ip': bridge['internalipaddress'],
                                    'type': 'bridge',
                                    'model': 'Philips Hue Bridge',
                                    'protocol': 'hue',
                                    'bridge_id': bridge['id'],
                                    'status': 'discovered'
                                })
                    print(f"[SmartDevice] Found {len(devices)} Hue bridges")
                except Exception as e:
                    print(f"[SmartDevice] Hue discovery error: {e}")

        except Exception as e:
            print(f"[SmartDevice] Hue scan failed: {e}")

        return devices

    async def _scan_network_hosts(self):
        """Scan network for active hosts (basic ping sweep) across all subnets"""
        devices = []
        try:
            print("[SmartDevice] Performing basic network scan across all subnets...")

            local_ip = self.get_local_ip()
            all_subnets = self.get_all_subnets_to_scan()

            print(f"[SmartDevice] Scanning subnets: {', '.join(all_subnets)}")

            for subnet_cidr in all_subnets:
                try:
                    network = ipaddress.ip_network(subnet_cidr, strict=False)

                    # Scan a subset of each network (first 20 hosts per subnet)
                    scan_tasks = []
                    for i in range(1, min(20, network.num_addresses - 1)):
                        host_ip = str(network.network_address + i)
                        if host_ip != local_ip:  # Skip our own IP
                            scan_tasks.append(self._check_host(host_ip))

                    # Run scans concurrently for this subnet
                    results = await asyncio.gather(*scan_tasks, return_exceptions=True)

                    subnet_devices = [result for result in results if isinstance(result, dict)]
                    devices.extend(subnet_devices)
                    print(f"[SmartDevice] Found {len(subnet_devices)} hosts in {subnet_cidr}")

                except Exception as e:
                    print(f"[SmartDevice] Failed to scan subnet {subnet_cidr}: {e}")

            print(f"[SmartDevice] Total found {len(devices)} active network hosts across all subnets")

        except Exception as e:
            print(f"[SmartDevice] Network scan failed: {e}")

        return devices

    async def _check_host(self, ip):
        """Check if a host is responding"""
        try:
            # Simple connectivity check
            reader, writer = await asyncio.wait_for(
                asyncio.open_connection(ip, 80),
                timeout=1.0
            )
            writer.close()
            await writer.wait_closed()

            return {
                'id': f"network_{ip.replace('.', '_')}",
                'name': f"Network Device ({ip})",
                'ip': ip,
                'type': 'network_device',
                'protocol': 'unknown',
                'status': 'active'
            }

        except:
            return None

    async def _scan_amazon_devices(self):
        """Scan for Amazon devices (Fire TV, Echo Dot)"""
        devices = []
        try:
            print("[SmartDevice] Scanning for Amazon devices (Fire TV, Echo Dot)...")

            network = self.network_range
            scan_tasks = []

            # Scan for potential Amazon devices - expand range for guest networks
            for i in range(1, min(254, network.num_addresses - 1)):  # Scan entire subnet
                host_ip = str(network.network_address + i)
                if host_ip != self.get_local_ip():
                    scan_tasks.append(self._check_amazon_device(host_ip))

            # Run scans concurrently (limit concurrency)
            semaphore = asyncio.Semaphore(20)  # Limit concurrent scans
            async def scan_with_semaphore(ip):
                async with semaphore:
                    return await self._check_amazon_device(ip)

            # Create and run tasks properly (scan fewer hosts for faster results)
            tasks = []
            for i in range(1, min(50, network.num_addresses - 1)):  # Reduced from 254 to 50
                host_ip = str(network.network_address + i)
                if host_ip != self.get_local_ip():
                    tasks.append(scan_with_semaphore(host_ip))

            results = await asyncio.gather(*tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, dict):
                    devices.append(result)

            print(f"[SmartDevice] Found {len(devices)} potential Amazon devices")
            return devices

        except Exception as e:
            print(f"[SmartDevice] Amazon device scan failed: {e}")
            import traceback
            traceback.print_exc()
            return []

    async def _check_amazon_device(self, ip):
        """Check if an IP address hosts an Amazon device"""
        try:
            # Common Amazon device ports (expanded list)
            amazon_ports = {
                # Fire TV / Fire Stick ports
                8008: {'type': 'streaming_device', 'model': 'Amazon Fire TV', 'name': 'Fire TV'},
                8009: {'type': 'streaming_device', 'model': 'Amazon Fire TV', 'name': 'Fire TV'},
                8080: {'type': 'streaming_device', 'model': 'Amazon Fire TV', 'name': 'Fire TV'},
                8443: {'type': 'streaming_device', 'model': 'Amazon Fire TV', 'name': 'Fire TV'},
                9050: {'type': 'streaming_device', 'model': 'Amazon Fire TV', 'name': 'Fire TV'},
                # Insignia Fire TV (uses same ports as Amazon Fire TV)
                60000: {'type': 'streaming_device', 'model': 'Insignia Fire TV', 'name': 'Insignia Fire TV'},
                # Echo devices
                4070: {'type': 'smart_speaker', 'model': 'Amazon Echo Dot', 'name': 'Echo Dot'},
                40317: {'type': 'smart_speaker', 'model': 'Amazon Echo', 'name': 'Amazon Echo'},
                55443: {'type': 'smart_speaker', 'model': 'Amazon Echo', 'name': 'Amazon Echo'},
                33434: {'type': 'smart_speaker', 'model': 'Amazon Echo', 'name': 'Amazon Echo'},
                49443: {'type': 'smart_speaker', 'model': 'Amazon Echo', 'name': 'Amazon Echo'},
                # Additional common IoT ports
                8883: {'type': 'iot_device', 'model': 'Smart Device', 'name': 'IoT Device'},
                1883: {'type': 'iot_device', 'model': 'Smart Device', 'name': 'IoT Device'},
            }

            # Check each Amazon port
            for port, device_info in amazon_ports.items():
                try:
                    reader, writer = await asyncio.wait_for(
                        asyncio.open_connection(ip, port),
                        timeout=1.5  # Faster timeout
                    )
                    writer.close()
                    await writer.wait_closed()

                    # Try to get hostname for better identification
                    hostname = "Unknown"
                    try:
                        hostname_info = socket.gethostbyaddr(ip)
                        hostname = hostname_info[0] if hostname_info else ip
                    except:
                        hostname = ip

                    return {
                        'id': f"{device_info['name'].lower().replace(' ', '')}_{ip.replace('.', '_')}",
                        'name': f"{device_info['name']} ({hostname})",
                        'ip': ip,
                        'hostname': hostname,
                        'type': device_info['type'],
                        'model': device_info['model'],
                        'protocol': 'amazon',
                        'ports': [port],
                        'status': 'active'
                    }
                except:
                    continue

            # Check for Amazon web interface (common on Fire TV)
            try:
                async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=3)) as session:
                    # Try common Fire TV web interface URLs
                    urls_to_check = [
                        f"http://{ip}:8080",
                        f"http://{ip}:8008",
                        f"http://{ip}:60000",  # Insignia Fire TV
                        f"http://{ip}"
                    ]

                    for url in urls_to_check:
                        try:
                            async with session.get(url, timeout=aiohttp.ClientTimeout(total=2)) as response:
                                if response.status == 200:
                                    content = await response.text()
                                    content_lower = content.lower()

                                    # Check for Amazon/Fire TV indicators
                                    if any(keyword in content_lower for keyword in ['amazon', 'fire tv', 'firetv', 'insignia']):
                                        device_type = 'streaming_device' if 'fire' in content_lower else 'amazon_device'
                                        device_name = 'Fire TV' if 'fire' in content_lower else 'Amazon Device'

                                        return {
                                            'id': f"amazon_{ip.replace('.', '_')}",
                                            'name': f"{device_name} ({ip})",
                                            'ip': ip,
                                            'type': device_type,
                                            'model': 'Amazon Device',
                                            'protocol': 'amazon',
                                            'web_interface': url,
                                            'status': 'active'
                                        }
                        except:
                            continue

            except:
                pass

            # Check for Amazon device discovery service
            try:
                # Some Amazon devices respond to specific discovery requests
                sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
                sock.settimeout(1)
                sock.sendto(b'AMAZON_DEVICE_DISCOVERY', (ip, 4070))
                try:
                    data, addr = sock.recvfrom(1024)
                    if data:
                        return {
                            'id': f"amazon_{ip.replace('.', '_')}",
                            'name': f"Amazon Device ({ip})",
                            'ip': ip,
                            'type': 'amazon_device',
                            'protocol': 'amazon',
                            'discovery_response': data.decode('utf-8', errors='ignore')[:50],
                            'status': 'active'
                        }
                finally:
                    sock.close()
            except:
                pass

        except Exception as e:
            # Debug: uncomment to see errors
            # print(f"[Debug] Amazon check failed for {ip}: {e}")
            pass

        return None

    async def _scan_network_hosts_enhanced(self):
        """Enhanced network host scanning with device identification"""
        devices = []
        try:
            print("[SmartDevice] Performing enhanced network scan...")

            network = self.network_range
            local_ip = self.get_local_ip()

            # Scan more hosts for better detection (limit concurrency)
            semaphore = asyncio.Semaphore(50)  # Limit to 50 concurrent scans
            async def scan_with_semaphore(ip):
                async with semaphore:
                    return await self._check_host_enhanced(ip)

            # Create and run tasks properly (scan fewer hosts for faster results)
            tasks = []
            for i in range(1, min(50, network.num_addresses - 1)):  # Reduced from 100 to 50
                host_ip = str(network.network_address + i)
                if host_ip != local_ip:
                    tasks.append(scan_with_semaphore(host_ip))

            results = await asyncio.gather(*tasks, return_exceptions=True)

            for result in results:
                if isinstance(result, dict):
                    devices.append(result)

            print(f"[SmartDevice] Found {len(devices)} active network hosts")
            return devices

        except Exception as e:
            print(f"[SmartDevice] Enhanced network scan failed: {e}")
            return []

    async def _check_host_enhanced(self, ip):
        """Enhanced host checking with device type detection"""
        try:
            # First try to get hostname - this often reveals device identity
            hostname = "Unknown"
            try:
                hostname_info = socket.gethostbyaddr(ip)
                hostname = hostname_info[0].lower() if hostname_info else ip
            except:
                hostname = ip

            # Check for specific device patterns in hostname
            device_patterns = {
                'fire': {'type': 'streaming_device', 'model': 'Amazon Fire TV', 'name': 'Fire TV'},
                'insignia': {'type': 'streaming_device', 'model': 'Insignia Fire TV', 'name': 'Insignia Fire TV'},
                'echo': {'type': 'smart_speaker', 'model': 'Amazon Echo Dot', 'name': 'Echo Dot'},
                'bulb': {'type': 'smart_bulb', 'model': 'Smart Light Bulb', 'name': 'Smart Bulb'},
                'light': {'type': 'smart_bulb', 'model': 'Smart Light Bulb', 'name': 'Smart Bulb'},
                'kasa': {'type': 'smart_device', 'model': 'TP-Link Kasa', 'name': 'Kasa Device'},
                'philips': {'type': 'smart_bulb', 'model': 'Philips Hue', 'name': 'Hue Device'},
                'hue': {'type': 'smart_bulb', 'model': 'Philips Hue', 'name': 'Hue Device'},
            }

            detected_device = None
            for pattern, device_info in device_patterns.items():
                if pattern in hostname:
                    detected_device = device_info
                    break

            # If hostname suggests a specific device, return it immediately
            if detected_device:
                return {
                    'id': f"{detected_device['name'].lower().replace(' ', '')}_{ip.replace('.', '_')}",
                    'name': f"{detected_device['name']} ({hostname})",
                    'ip': ip,
                    'hostname': hostname,
                    'type': detected_device['type'],
                    'model': detected_device['model'],
                    'protocol': 'detected_by_hostname',
                    'ports': [],
                    'status': 'active'
                }

            # Quick ping check
            ping_result = await asyncio.create_subprocess_shell(
                f"ping -n 1 -w 1000 {ip}" if platform.system() == "Windows"
                else f"ping -c 1 -W 1 {ip}",
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE
            )
            await ping_result.wait()

            if ping_result.returncode != 0:
                return None

            # Try to identify device type
            device_info = {
                'id': f"network_{ip.replace('.', '_')}",
                'ip': ip,
                'status': 'active'
            }

            # Check common ports to identify device type
            try:
                # HTTP port (many smart devices have web interfaces)
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(ip, 80),
                    timeout=1.0
                )
                writer.close()
                await writer.wait_closed()
                device_info.update({
                    'name': f"Web Device ({ip})",
                    'type': 'web_device',
                    'protocol': 'http',
                    'ports': [80]
                })
                return device_info
            except:
                pass

            # HTTPS port
            try:
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(ip, 443),
                    timeout=1.0
                )
                writer.close()
                await writer.wait_closed()
                device_info.update({
                    'name': f"Secure Device ({ip})",
                    'type': 'secure_device',
                    'protocol': 'https',
                    'ports': [443]
                })
                return device_info
            except:
                pass

            # Default network device
            device_info.update({
                'name': f"Network Device ({ip})",
                'type': 'network_device',
                'protocol': 'unknown'
            })
            return device_info

        except:
            return None

    async def get_devices(self, force_refresh=False):
        """Get all discovered and managed devices"""
        try:
            # Always scan for new devices if requested or if we haven't scanned recently
            if force_refresh or not self.discovered_devices:
                await self.scan_network_devices(force_refresh)

            # Combine discovered and managed devices
            all_devices = []

            # Add discovered devices
            for device in self.discovered_devices:
                device_copy = device.copy()
                device_copy['source'] = 'discovered'
                all_devices.append(device_copy)

            # Add managed devices (these are user-approved and configured)
            for device in self.managed_devices:
                device_copy = device.copy()
                device_copy['source'] = 'managed'
                all_devices.append(device_copy)

            return all_devices

        except Exception as e:
            print(f"[SmartDevice] Failed to get devices: {e}")
            return []

    def add_managed_device(self, device_id):
        """Add a discovered device to managed devices list"""
        try:
            # Find device in discovered list
            device = None
            for d in self.discovered_devices:
                if d['id'] == device_id:
                    device = d.copy()
                    break

            if device:
                # Mark as managed
                device['managed'] = True
                device['added_date'] = datetime.now().isoformat()
                self.managed_devices.append(device)
                print(f"[SmartDevice] Added managed device: {device['name']}")
                return True
            else:
                print(f"[SmartDevice] Device {device_id} not found in discovered devices")
                return False
        except Exception as e:
            print(f"[SmartDevice] Error adding managed device: {e}")
            return False

    def add_manual_device(self, ip, device_type, name, model=None):
        """Manually add a device by IP address"""
        try:
            # Get hostname if possible
            hostname = "Unknown"
            try:
                hostname_info = socket.gethostbyaddr(ip)
                hostname = hostname_info[0] if hostname_info else ip
            except:
                hostname = ip

            device = {
                'id': f"manual_{name.lower().replace(' ', '')}_{ip.replace('.', '_')}",
                'name': f"{name} ({hostname})",
                'ip': ip,
                'hostname': hostname,
                'type': device_type,
                'model': model or name,
                'protocol': 'manual',
                'ports': [],
                'status': 'active',
                'managed': True,
                'added_date': datetime.now().isoformat()
            }

            # Add to discovered devices if not already present
            if device['id'] not in [d['id'] for d in self.discovered_devices]:
                self.discovered_devices.append(device)

            # Add to managed devices
            if device['id'] not in [d['id'] for d in self.managed_devices]:
                self.managed_devices.append(device)
                print(f"[SmartDevice] Added manual device: {device['name']} at {ip}")
                return True
            else:
                print(f"[SmartDevice] Device already managed: {device['name']}")
            return True

        except Exception as e:
            print(f"[SmartDevice] Failed to add manual device: {e}")
            return False

    async def control_adb_device(self, device_ip: str, command: str) -> str:
        """Control an Android device via ADB over network"""
        try:
            # ADB commands for Fire TV control
            adb_commands = {
                'power': 'input keyevent 26',  # Power toggle
                'home': 'input keyevent 3',    # Home button
                'back': 'input keyevent 4',    # Back button
                'enter': 'input keyevent 66',  # Enter/OK
                'up': 'input keyevent 19',     # Up arrow
                'down': 'input keyevent 20',   # Down arrow
                'left': 'input keyevent 21',   # Left arrow
                'right': 'input keyevent 22',  # Right arrow
                'volume_up': 'input keyevent 24',   # Volume up
                'volume_down': 'input keyevent 25', # Volume down
                'volume_mute': 'input keyevent 164', # Volume mute
                'netflix': 'monkey -p com.netflix.ninja -c android.intent.category.LAUNCHER 1',
                'youtube': 'monkey -p com.google.android.youtube.tv -c android.intent.category.LAUNCHER 1',
                'prime_video': 'monkey -p com.amazon.avod.thirdpartyclient -c android.intent.category.LAUNCHER 1',
                'hulu': 'monkey -p com.hulu.plus -c android.intent.category.LAUNCHER 1',
                'disney_plus': 'monkey -p com.disney.disneyplus -c android.intent.category.LAUNCHER 1',
                'hbo_max': 'monkey -p com.hbo.hbonow -c android.intent.category.LAUNCHER 1',
                'spotify': 'monkey -p com.spotify.tv.android -c android.intent.category.LAUNCHER 1',
            }

            # Check if device is reachable first
            try:
                reader, writer = await asyncio.wait_for(
                    asyncio.open_connection(device_ip, 5555),
                    timeout=2.0
                )
                writer.close()
                await writer.wait_closed()
            except:
                return f"Device at {device_ip} is not reachable. Please ensure ADB debugging is enabled and the device is on the same network."

            # Execute ADB command
            if command in adb_commands:
                adb_cmd = adb_commands[command]
                full_command = f"adb connect {device_ip}:5555 && adb -s {device_ip}:5555 shell {adb_cmd}"

                # Run ADB command
                process = await asyncio.create_subprocess_shell(
                    full_command,
                    stdout=asyncio.subprocess.PIPE,
                    stderr=asyncio.subprocess.PIPE,
                    cwd=os.getcwd()
                )

                stdout, stderr = await process.communicate()

                if process.returncode == 0:
                    return f"Successfully executed '{command}' on device {device_ip}"
                else:
                    error_msg = stderr.decode().strip() if stderr else "Unknown error"
                    return f"Failed to execute '{command}': {error_msg}"
            else:
                return f"Unknown ADB command: {command}"

        except Exception as e:
            return f"ADB control failed: {str(e)}"

    def add_scan_subnet(self, subnet_cidr):
        """Add an additional subnet to scan for devices"""
        if subnet_cidr not in self.additional_subnets:
            self.additional_subnets.append(subnet_cidr)
            print(f"[SmartDevice] Added subnet to scan: {subnet_cidr}")
            return True
        return False

    def remove_scan_subnet(self, subnet_cidr):
        """Remove a subnet from scanning"""
        if subnet_cidr in self.additional_subnets:
            self.additional_subnets.remove(subnet_cidr)
            print(f"[SmartDevice] Removed subnet from scanning: {subnet_cidr}")
            return True
        return False

    def get_all_subnets_to_scan(self):
        """Get all subnets to scan including local and additional ones"""
        subnets = []

        # Add local subnet
        local_subnet = self.get_local_subnet()
        if local_subnet:
            subnets.append(local_subnet)

        # Add additional subnets
        subnets.extend(self.additional_subnets)

        return list(set(subnets))  # Remove duplicates

    def get_local_subnet(self):
        """Get the local subnet in CIDR notation"""
        try:
            local_ip = self.get_local_ip()
            if local_ip:
                # Assume /24 subnet (most common)
                ip_parts = local_ip.split('.')
                return f"{ip_parts[0]}.{ip_parts[1]}.{ip_parts[2]}.0/24"
        except Exception as e:
            print(f"[SmartDevice] Error getting local subnet: {e}")
        return None

    async def control_device(self, device_id, action, value=None):
        """Control a managed device"""
        try:
            # Find device in managed list
            device = None
            for d in self.managed_devices:
                if d['id'] == device_id or device_id.lower() in d['name'].lower():
                    device = d
                    break

            if not device:
                return f"Device '{device_id}' not found in managed devices. Use 'scan network devices' first."

            protocol = device.get('protocol', 'unknown')

            if protocol == 'kasa':
                return await self._control_kasa_device(device, action, value)
            elif protocol == 'hue':
                return await self._control_hue_device(device, action, value)
            else:
                return f"Device '{device['name']}' uses unsupported protocol '{protocol}'"

        except Exception as e:
            return f"Failed to control device: {str(e)}"

    async def _control_kasa_device(self, device, action, value=None):
        """Control a TP-Link Kasa device"""
        try:
            from kasa import SmartDevice

            # Connect to device
            dev = SmartDevice(device['ip'])
            await dev.update()

            if action.lower() in ['on', 'turn on']:
                await dev.turn_on()
                return f"Turned on {device['name']}"

            elif action.lower() in ['off', 'turn off']:
                await dev.turn_off()
                return f"Turned off {device['name']}"

            elif action.lower() in ['toggle']:
                if dev.is_on:
                    await dev.turn_off()
                    return f"Turned off {device['name']}"
                else:
                    await dev.turn_on()
                    return f"Turned on {device['name']}"

            elif action.lower() in ['brightness'] and value and hasattr(dev, 'brightness'):
                brightness = min(max(int(value), 0), 100)
                await dev.set_brightness(brightness)
                return f"Set {device['name']} brightness to {brightness}%"

            else:
                return f"Unsupported action '{action}' for Kasa device {device['name']}"

        except ImportError:
            return "TP-Link Kasa library not installed. Install with: pip install python-kasa"
        except Exception as e:
            return f"Failed to control Kasa device: {str(e)}"

    async def _control_hue_device(self, device, action, value=None):
        """Control a Philips Hue device"""
        try:
            # This would require Philips Hue API
            # For now, return a placeholder
            return f"Hue device control not yet implemented for {device['name']}. Action: {action}"

        except Exception as e:
            return f"Failed to control Hue device: {str(e)}"

    def get_device_status(self, device_id):
        """Get status of a device"""
        try:
            # Find device
            device = None
            for d in self.managed_devices + self.discovered_devices:
                if d['id'] == device_id or device_id.lower() in d['name'].lower():
                    device = d
                    break

            if not device:
                return f"Device '{device_id}' not found."

            status_lines = [
                f"Device: {device['name']}",
                f"Type: {device['type']}",
                f"Protocol: {device['protocol']}",
                f"IP: {device.get('ip', 'Unknown')}",
                f"Status: {device.get('status', 'Unknown')}",
                f"Source: {device.get('source', 'unknown')}"
            ]

            if device.get('model'):
                status_lines.append(f"Model: {device['model']}")

            return "\n".join(status_lines)

        except Exception as e:
            return f"Failed to get device status: {str(e)}"

    async def get_devices(self, force_refresh=False):
        """Get all discovered and managed devices"""
        try:
            now = datetime.now()

            # Check if we need to refresh (every 30 minutes)
            if not force_refresh and self.last_refresh and (now - self.last_refresh) < self.refresh_interval and self.devices:
                print(f"[SmartDevice] Using cached devices ({len(self.devices)} devices)")
                return self.devices

            print("[SmartDevice] Getting all smart devices...")

            # Combine discovered and managed devices
            all_devices = []

            # Add discovered devices
            for device in self.discovered_devices:
                device_copy = device.copy()
                device_copy['source'] = 'discovered'
                all_devices.append(device_copy)

            # Add managed devices (these are user-approved and configured)
            for device in self.managed_devices:
                device_copy = device.copy()
                device_copy['source'] = 'managed'
                all_devices.append(device_copy)

            # Update cache
            self.devices = all_devices
            self.last_refresh = now

            return all_devices

        except Exception as e:
            print(f"[SmartDevice] Failed to get devices: {e}")
            return []

    async def _scrape_alexa_devices(self):
        """Scrape device names from Alexa web interface"""
        try:
            # This is a simplified approach - in practice, this would require
            # proper session management and handling of dynamic content

            devices = []

            # For now, let's try a simple HTTP request to see if we can access the devices page
            async with aiohttp.ClientSession() as session:
                # Try to access Alexa devices page
                url = "https://alexa.amazon.com/api/devices-v2/device"

                # We would need proper authentication cookies here
                # This is complex and may require browser automation

                print("[Alexa] Attempting to access Alexa devices API...")

                # For now, return empty list to trigger fallback
                return []

        except Exception as e:
            print(f"[Alexa] Device scraping error: {e}")
            return []

    def _get_generic_devices(self):
        """Return generic device list with helpful instructions"""
        return [
            {
                'id': 'user_devices_needed',
                'name': 'YOUR DEVICES HERE',
                'type': 'system',
                'category': 'instructions',
                'provider': 'alexa_web',
                'note': 'Tell Alfred your device names: "my alexa devices are: Living Room Light, Kitchen Lamp, Bedroom Fan"'
            },
            {
                'id': 'example_light',
                'name': 'Living Room Light',
                'type': 'light',
                'category': 'lighting',
                'provider': 'alexa_web',
                'note': 'Example device - replace with your real device names'
            },
            {
                'id': 'example_thermostat',
                'name': 'Thermostat',
                'type': 'thermostat',
                'category': 'climate',
                'provider': 'alexa_web',
                'note': 'Example device - replace with your real device names'
            }
        ]

    def add_user_devices(self, device_names):
        """Add user-specified device names"""
        print(f"[Alexa] Adding user devices: {device_names}")

        # Clear existing generic devices and add user devices
        self.devices = []

        for name in device_names:
            # Try to infer device type from name
            device_type = self._infer_device_type(name)
            category = self._get_category_for_type(device_type)

            self.devices.append({
                'id': name.lower().replace(' ', '_'),
                'name': name,
                'type': device_type,
                'category': category,
                'provider': 'alexa_user_defined'
            })

        self.last_refresh = datetime.now()
        print(f"[Alexa] Added {len(self.devices)} user-defined devices")

    def _infer_device_type(self, device_name):
        """Infer device type from name"""
        name_lower = device_name.lower()

        if any(word in name_lower for word in ['light', 'lamp', 'bulb', 'led']):
            return 'light'
        elif any(word in name_lower for word in ['thermostat', 'temperature', 'heat', 'ac']):
            return 'thermostat'
        elif any(word in name_lower for word in ['speaker', 'echo', 'sound']):
            return 'speaker'
        elif any(word in name_lower for word in ['tv', 'television', 'screen']):
            return 'tv'
        elif any(word in name_lower for word in ['lock', 'door']):
            return 'lock'
        elif any(word in name_lower for word in ['switch', 'outlet', 'plug']):
            return 'switch'
        elif any(word in name_lower for word in ['fan']):
            return 'fan'
        elif any(word in name_lower for word in ['camera', 'cam']):
            return 'camera'
        else:
            return 'device'  # Generic

    def _get_category_for_type(self, device_type):
        """Get category for device type"""
        category_map = {
            'light': 'lighting',
            'thermostat': 'climate',
            'speaker': 'entertainment',
            'tv': 'entertainment',
            'lock': 'security',
            'switch': 'appliances',
            'fan': 'climate',
            'camera': 'security',
            'device': 'other'
        }
        return category_map.get(device_type, 'other')

    async def control_device(self, device_name, action, value=None):
        """Control an Alexa device via web interface"""
        try:
            # Find device by name (case-insensitive partial match)
            device = None
            for d in self.devices:
                if device_name.lower() in d['name'].lower():
                    device = d
                    break

            if not device:
                available_devices = [d['name'] for d in self.devices]
                return f"Device '{device_name}' not found. Available device types: {', '.join(available_devices[:10])}..."

            # Generate appropriate Alexa voice command
            if action.lower() in ['on', 'turn on', 'enable']:
                voice_command = f"Alexa, turn on {device['name']}"
                result = f"Opening Alexa web interface. Say: '{voice_command}'"

            elif action.lower() in ['off', 'turn off', 'disable']:
                voice_command = f"Alexa, turn off {device['name']}"
                result = f"Opening Alexa web interface. Say: '{voice_command}'"

            elif action.lower() in ['toggle', 'switch']:
                voice_command = f"Alexa, turn on {device['name']}"  # Toggle not directly supported, use on
                result = f"Opening Alexa web interface. Say: '{voice_command}'"

            elif action.lower() in ['brightness', 'dim'] and value:
                brightness = min(max(int(value), 0), 100)
                voice_command = f"Alexa, set {device['name']} to {brightness} percent"
                result = f"Opening Alexa web interface. Say: '{voice_command}'"

            elif action.lower() in ['color', 'colour'] and value:
                voice_command = f"Alexa, set {device['name']} to {value}"
                result = f"Opening Alexa web interface. Say: '{voice_command}'"

            else:
                result = f"Opening Alexa web interface for {device['name']}. Supported actions: on/off/toggle/brightness/color"

            # Open Alexa web interface
            try:
                # This will be handled by the open_application function
                # We'll return the voice command that should be spoken
                print(f"[Alexa] {result}")
                return result + "\n\n💡 Tip: Make sure your Alexa device is nearby and listening!"
            except:
                return result

        except Exception as e:
            error_msg = f"Failed to control device '{device_name}': {str(e)}"
            print(f"[Alexa] {error_msg}")
            return error_msg

    async def get_device_status(self, device_name):
        """Get status information for a device type"""
        try:
            # Find device by name
            device = None
            for d in self.devices:
                if device_name.lower() in d['name'].lower():
                    device = d
                    break

            if not device:
                available_devices = [d['name'] for d in self.devices]
                return f"Device type '{device_name}' not found. Available types: {', '.join(available_devices[:10])}..."

            status_lines = [
                f"Device Type: {device['name']}",
                f"Category: {device['category']}",
                f"Device Type: {device['type']}",
                "",
                "📱 To check status:",
                f"   1. Open Alexa app on your phone",
                f"   2. Navigate to Devices",
                f"   3. Find your {device['name']}",
                f"   4. Check current status and controls",
                "",
                "🎤 Or ask Alexa directly:",
                f"   'Alexa, what's the status of {device['name']}?'"
            ]

            return "\n".join(status_lines)

        except Exception as e:
            error_msg = f"Failed to get device info: {str(e)}"
            print(f"[Alexa] {error_msg}")
            return error_msg

# Global Alexa agent instance
alexa_agent = None

# Global instance
smart_device_agent = None

def get_smart_device_agent():
    """Get or create Smart Device agent instance"""
    global smart_device_agent
    if smart_device_agent is None:
        smart_device_agent = SmartDeviceAgent()
    return smart_device_agent
