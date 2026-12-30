"Read-only access to the memory of the running COH1 process."

import ctypes
import logging

import pymem.exception
import pymem.memory
import pymem.process
from pymem.ressources import kernel32

PROCESS_NAME = b"reliccoh.exe"

# Only the rights that are needed: SYNCHRONIZE, QUERY_INFORMATION and VM_READ.
PROCESS_ACCESS = 0x00100000 | 0x0400 | 0x0010
WAIT_TIMEOUT = 0x102

MEM_COMMIT = 0x1000
MEM_PRIVATE = 0x20000
PAGE_READWRITE = 0x04
PAGE_EXECUTE_READWRITE = 0x40
PAGE_GUARD = 0x100

# Memory is searched in pieces of this size, which caps the memory used.
SEARCH_CHUNK = 4 * 1024 * 1024


class GameProcess:
    "One open handle to RelicCOH.exe."

    def __init__(self, process_id, handle, base_address):
        self.process_id = process_id
        self.handle = handle
        self.base_address = base_address

    @classmethod
    def find(cls):
        "Returns the running game, or None."
        process_id = None
        # The list is always read to the end, because pymem only releases
        # its snapshot of the running processes when it gets there.
        for entry in pymem.process.list_processes():
            if entry.szExeFile.lower() == PROCESS_NAME:
                process_id = entry.th32ProcessID
        if not process_id:
            return None

        handle = pymem.process.open(process_id, process_access=PROCESS_ACCESS)
        if not handle:
            logging.error("Found the game but Windows refused access to it.")
            return None
        module = pymem.process.base_module(handle)
        if not module:
            # The game is still starting, or is just closing.
            pymem.process.close_handle(handle)
            return None
        return cls(process_id, handle, module.lpBaseOfDll)

    def is_running(self) -> bool:
        "True until the process exits."
        return bool(self.handle) and (
            kernel32.WaitForSingleObject(self.handle, 0) == WAIT_TIMEOUT)

    def close(self):
        "Releases the handle."
        if self.handle:
            pymem.process.close_handle(self.handle)
            self.handle = None

    def read_bytes(self, address, size) -> bytes | None:
        "Returns None when the memory cannot be read."
        try:
            return pymem.memory.read_bytes(self.handle, address, size)
        except pymem.exception.WinAPIError:
            return None

    def read_float(self, address) -> float | None:
        "Returns None when the memory cannot be read."
        try:
            return pymem.memory.read_float(self.handle, address)
        except pymem.exception.WinAPIError:
            return None

    def follow_pointers(self, offset, offsets) -> int | None:
        """Follows a pointer chain that starts at an offset in the game's
        module, and returns the address that it ends at."""
        try:
            # The game is 32 bit, so its pointers are unsigned 4 byte values.
            address = pymem.memory.read_ulong(
                self.handle, self.base_address + offset)
            for step in offsets[:-1]:
                address = pymem.memory.read_ulong(self.handle, address + step)
        except pymem.exception.WinAPIError:
            return None
        return address + offsets[-1]

    def _writable_regions(self):
        "Yields the start and size of each private, writable region."
        address = 0
        while True:
            try:
                region = pymem.memory.virtual_query(self.handle, address)
            except pymem.exception.WinAPIError:
                return  # past the end of the address space
            if not region.RegionSize:
                return
            if (
                region.State == MEM_COMMIT
                and region.Type == MEM_PRIVATE
                and region.Protect & (PAGE_READWRITE | PAGE_EXECUTE_READWRITE)
                and not region.Protect & PAGE_GUARD
            ):
                yield address, region.RegionSize
            address += region.RegionSize

    def search(self, needle: bytes):
        "Yields the address of every occurrence of needle in the game's data."
        buffer = bytearray(SEARCH_CHUNK)
        overlap = len(needle) - 1
        for start, size in self._writable_regions():
            offset = 0
            while offset < size:
                length = min(SEARCH_CHUNK, size - offset)
                target = (ctypes.c_char * length).from_buffer(buffer)
                success = kernel32.ReadProcessMemory(
                    self.handle, start + offset, target, length, None)
                del target
                if success:
                    found = buffer.find(needle, 0, length)
                    while found != -1:
                        yield start + offset + found
                        found = buffer.find(needle, found + 1, length)
                if offset + length >= size:
                    break
                # Overlap the pieces so a match across the edge is found.
                offset += length - overlap
