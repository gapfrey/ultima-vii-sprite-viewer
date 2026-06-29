import struct
from typing import Optional, Dict, Tuple, List
import numpy as np
from PIL import Image


class ShapeFrame:
        
    def __init__(self, data: bytes, width: int, height: int, xleft: int, yabove: int, is_rle: bool = True):
        self.data = data
        self.width = width
        self.height = height
        self.xleft = xleft
        self.yabove = yabove
        self.is_rle = is_rle
        self._decoded_pixels = None
    
    def get_pixels(self, palette_data: bytes) -> List[List[Tuple[int, int, int, int]]]:
        """Decode frame pixels to RGBA, with caching."""
        if self._decoded_pixels is not None:
            return self._decoded_pixels
        
        if self.is_rle:
            pixels = self._decode_rle_frame(palette_data)
        else:
            pixels = self._decode_flat_frame(palette_data)
        
        self._decoded_pixels = pixels
        return pixels
    
    def _decode_rle_frame(self, palette_data: bytes) -> List[List[Tuple[int, int, int, int]]]:
        """Decode RLE compressed frame."""
        from io import BytesIO
        
        stream = BytesIO(self.data)
        stream.seek(8)  # Skip header
        
        # Read frame dimensions from header
        MaxX, OffsetX, OffsetY, MaxY = struct.unpack_from("<hhhh", self.data, 0)
        width = OffsetX + MaxX + 1
        height = OffsetY + MaxY + 1
        
        # Initialize with transparency
        span_list = np.full((height, width), 0xFF, dtype=np.uint8)
        
        while True:
            try:
                block_data = struct.unpack_from("<H", stream.read(2))[0]
                if block_data == 0:
                    break
                
                block_length = block_data >> 1
                block_type = block_data & 1
                
                XStart, YStart = struct.unpack_from("<hh", stream.read(4))
                corrected_x = max(XStart + OffsetX, 0)
                corrected_y = max(YStart + OffsetY, 0)
                
                if block_type == 0:  # Uncompressed
                    values = stream.read(block_length)
                else:  # RLE compressed
                    values = []
                    while len(values) < block_length:
                        run_data = ord(stream.read(1))
                        run_length = run_data >> 1
                        run_type = run_data & 1
                        if run_type == 0:
                            values.extend(stream.read(run_length))
                        else:
                            value = ord(stream.read(1))
                            values.extend([value] * run_length)
                
                # Update span list
                for i, value in enumerate(values):
                    if corrected_y < height and corrected_x + i < width:
                        span_list[corrected_y, corrected_x + i] = value
                        
            except (struct.error, IndexError):
                break
        
        # Convert to RGBA
        image = [[None for _ in range(width)] for _ in range(height)]
        for y in range(height):
            for x in range(width):
                pixel_data = int(span_list[y, x])
                if pixel_data == 0xFF:  # Transparency
                    image[y][x] = (0, 0, 0, 0)
                else:
                    offset = 0x100 + (pixel_data * 3)
                    r, g, b = palette_data[offset:offset+3]

                    image[y][x] = (
                        min(r * 4, 255),
                        min(g * 4, 255),
                        min(b * 4, 255),
                        255,
                    )
        
        return image
    
    def _decode_flat_frame(self, palette_data: bytes) -> List[List[Tuple[int, int, int, int]]]:
        """Decode flat 8x8 tile frame."""
        def palette_to_rgb(index: int) -> Tuple[int, int, int, int]:
            offset = 0x100 + (index * 3)
            r, g, b = palette_data[offset:offset+3]

            return (
                min(r * 4, 255),
                min(g * 4, 255),
                min(b * 4, 255),
                255,
            )
        
        pixels = []
        for row in range(8):
            row_pixels = []
            for col in range(8):
                pixel_index = self.data[row * 8 + col]
                rgb = palette_to_rgb(pixel_index)
                row_pixels.append(rgb)
            pixels.append(row_pixels)
        
        return pixels


class Shape:
    """A shape containing multiple frames."""
    
    def __init__(self, shape_id: int, frames_data: List[bytes], frame_offsets: List[int], 
                 frame_lengths: List[int], is_flat: bool = False):
        self.shape_id = shape_id
        self.frames_data = frames_data
        self.frame_offsets = frame_offsets
        self.frame_lengths = frame_lengths
        self.is_flat = is_flat
        self._frames: Dict[int, ShapeFrame] = {}
        self._num_frames = len(frame_offsets)
    
    def get_num_frames(self) -> int:
        return self._num_frames
    
    def get_frame(self, frame_id: int, palette_data: bytes) -> Optional[ShapeFrame]:
        if frame_id < 0 or frame_id >= self._num_frames:
            return None
        
        if frame_id in self._frames:
            return self._frames[frame_id]
        
        # Decode frame on demand
        frame_data = self.frames_data[frame_id]
        if not frame_data:
            return None
        
        if self.is_flat:
            # 8x8 flat tile
            frame = ShapeFrame(frame_data, 8, 8, 8, 8, is_rle=False)
        else:
            # RLE frame - read dimensions from header
            if len(frame_data) < 8:
                return None
            MaxX, OffsetX, OffsetY, MaxY = struct.unpack_from("<hhhh", frame_data, 0)
            width = OffsetX + MaxX + 1
            height = OffsetY + MaxY + 1
            frame = ShapeFrame(frame_data, width, height, width, height, is_rle=True)
        
        self._frames[frame_id] = frame
        return frame


class VgaFile:
       
    def __init__(self, shapes_path: str, palette_path: str):
        self.shapes_path = shapes_path
        self.palette_path = palette_path
        self._shapes_data = None
        self._palette_data = None
        self._shape_offsets: Dict[int, Tuple[int, int]] = {}  # shape_id -> (offset, length)
        self._shapes: Dict[int, Shape] = {}
        self._num_shapes = 0
        self._loaded = False
    
    def load(self):
        """Load file headers and build index."""
        if self._loaded:
            return
        
        # Load palette once
        with open(self.palette_path, 'rb') as f:
            self._palette_data = f.read()
        
        # Load shapes file
        with open(self.shapes_path, 'rb') as f:
            self._shapes_data = f.read()
        
        # Build shape index from 0x80 table
        self._build_shape_index()
        self._loaded = True
    
    def _build_shape_index(self):
        """Build index of shape offsets and lengths."""
        # Read shape count from header (first 4 bytes)
        if len(self._shapes_data) < 4:
            return
        
        # Dynamically determine the number of shapes by scanning the index table
        # The index table starts at 0x80, each entry is 8 bytes (4 for offset, 4 for length)
        max_possible_shapes = (len(self._shapes_data) - 0x80) // 8
        highest_shape_id = -1
        
        # Scan through all possible shape entries to find valid shapes
        for shape_id in range(max_possible_shapes):
            offset_pos = 0x80 + shape_id * 8
            if offset_pos + 8 <= len(self._shapes_data):
                shape_offset = struct.unpack_from("<I", self._shapes_data, offset_pos)[0]
                shape_length = struct.unpack_from("<I", self._shapes_data, offset_pos + 4)[0]
                
                # Valid shapes have non-zero offset and length
                if shape_offset > 0 and shape_length > 0:
                    self._shape_offsets[shape_id] = (shape_offset, shape_length)
                    highest_shape_id = shape_id  # Track the highest valid shape ID
        
        # Set the total number of shapes to be the highest shape ID + 1
        # This ensures we can access shapes 0 through highest_shape_id
        self._num_shapes = highest_shape_id + 1 if highest_shape_id >= 0 else 0
    
    def get_num_shapes(self) -> int:
        """Get total number of shapes."""
        if not self._loaded:
            self.load()
        return self._num_shapes
    
    def get_num_frames(self, shape_id: int) -> int:
        """Get number of frames for a shape."""
        if not self._loaded:
            self.load()
        
        if shape_id not in self._shape_offsets:
            return 0
        
        if shape_id in self._shapes:
            return self._shapes[shape_id].get_num_frames()
        
        # Read frame count from shape header
        shape_offset, shape_length = self._shape_offsets[shape_id]
        if shape_offset + 4 > len(self._shapes_data):
            return 0
        
        # Read number of frames from shape header
        num_frames = (struct.unpack_from("<I", self._shapes_data, shape_offset + 4)[0] - 4) // 4
        return max(0, num_frames)
    
    def get_shape(self, shape_id: int) -> Optional[Shape]:
        if not self._loaded:
            self.load()
        
        if shape_id in self._shapes:
            return self._shapes[shape_id]
        
        if shape_id not in self._shape_offsets:
            return None
        
        # Load shape on demand
        shape_offset, shape_length = self._shape_offsets[shape_id]
        shape_data = self._shapes_data[shape_offset:shape_offset + shape_length]
        
        if len(shape_data) < 8:
            return None
        
        # Determine if this is a flat tile (shapes 0-0x95) or RLE shape
        is_flat = shape_id < 0x96
        
        if is_flat:
            # Flat 8x8 tiles
            tile_size = 8 * 8
            num_frames = shape_length // tile_size
            frames_data = []
            frame_offsets = []
            frame_lengths = []
            
            for frame_id in range(num_frames):
                frame_offset = frame_id * tile_size
                if frame_offset + tile_size <= shape_length:
                    frame_data = shape_data[frame_offset:frame_offset + tile_size]
                    frames_data.append(frame_data)
                    frame_offsets.append(frame_offset)
                    frame_lengths.append(tile_size)
            
            shape = Shape(shape_id, frames_data, frame_offsets, frame_lengths, is_flat=True)
        else:
            # RLE shapes
            num_frames = (struct.unpack_from("<I", shape_data, 4)[0] - 4) // 4
            frames_data = []
            frame_offsets = []
            frame_lengths = []
            
            for frame_id in range(num_frames):
                frame_offset_pos = 4 + frame_id * 4
                if frame_offset_pos + 4 <= len(shape_data):
                    frame_offset = struct.unpack_from("<I", shape_data, frame_offset_pos)[0]
                    
                    if frame_id < num_frames - 1:
                        next_frame_offset = struct.unpack_from("<I", shape_data, frame_offset_pos + 4)[0]
                        frame_length = next_frame_offset - frame_offset
                    else:
                        frame_length = shape_length - frame_offset
                    
                    if frame_offset + frame_length <= shape_length:
                        frame_data = shape_data[frame_offset:frame_offset + frame_length]
                        frames_data.append(frame_data)
                        frame_offsets.append(frame_offset)
                        frame_lengths.append(frame_length)
            
            shape = Shape(shape_id, frames_data, frame_offsets, frame_lengths, is_flat=False)
        
        self._shapes[shape_id] = shape
        return shape
    
    def get_frame_pixels(self, shape_id: int, frame_id: int) -> Optional[List[List[Tuple[int, int, int, int]]]]:
        """Get decoded pixels for a specific shape/frame."""
        shape = self.get_shape(shape_id)
        if not shape:
            return None
        
        frame = shape.get_frame(frame_id, self._palette_data)
        if not frame:
            return None
        
        return frame.get_pixels(self._palette_data)
    
    def get_palette_data(self) -> bytes:
        """Get raw palette data."""
        if not self._loaded:
            self.load()
        return self._palette_data
