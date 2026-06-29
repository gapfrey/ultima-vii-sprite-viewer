import numpy as np
import pandas as pd
import struct
from io import BytesIO


def extract_shape(shape_id, frame_id, shapes_data, palette_data):
    try:
        shape_id = int(shape_id, 16) if isinstance(shape_id, str) else int(shape_id)
        frame_id = int(frame_id) if isinstance(frame_id, str) else int(frame_id)
    except ValueError:
        print("Error: shape_id or frame_id is not a valid number or hex string.")
        return

    if frame_id > 31:
        print("Warning: frame_id exceeds the maximum allowed value of 31. Operation aborted.")
        return

    columns = ['Shape ID', 'Number of Frames', 'Frame ID', 'Width', 'Height', 'Pixels']
    shapes_df = pd.DataFrame(columns=columns)

    if shape_id < 0x96:
        TILE_SIZE = 8 * 8

        def palette_to_rgb(index, palette_data):
            offset = 0x100 + (index * 3)
            r, g, b = palette_data[offset:offset+3]
            return (min(r * 4, 255), min(g * 4, 255), min(b * 4, 255), 255)

        shape_index_offset = 0x80 + shape_id * 8
        shape_offset = int.from_bytes(shapes_data[shape_index_offset:shape_index_offset+4], 'little')

        frame_offset = shape_offset + (frame_id * TILE_SIZE)
        pixels = []
        for row in range(8):
            row_pixels = []
            for col in range(8):
                pixel_index = shapes_data[frame_offset + row * 8 + col]
                rgb = palette_to_rgb(pixel_index, palette_data)
                row_pixels.append(rgb)
            pixels.append(row_pixels)

        tiles_df = pd.DataFrame([
            {
                'Shape ID': shape_id,
                'Frame ID': frame_id,
                'Width': 8,
                'Height': 8,
                'Pixels': pixels,
            }
        ])
        return tiles_df

    def extract_frame_pixels(shpData, frameOffset, frameLength):
        frameData = shpData[frameOffset:frameOffset+frameLength]
        stream = BytesIO(frameData)
        stream.seek(8)

        MaxX, OffsetX, OffsetY, MaxY = struct.unpack_from("<hhhh", frameData, 0)
        width = OffsetX + MaxX + 1
        height = OffsetY + MaxY + 1

        spanList = np.full((height, width), 0xFF)

        while True:
            try:
                blockData = struct.unpack_from("<H", stream.read(2))[0]
                if blockData == 0:
                    break

                blockLength = blockData >> 1
                blockType = blockData & 1

                XStart, YStart = struct.unpack_from("<hh", stream.read(4))
                correctedXStart = max(XStart + OffsetX, 0)
                correctedYStart = max(YStart + OffsetY, 0)
                if blockType == 0:
                    values = stream.read(blockLength)
                else:
                    values = []
                    while len(values) < blockLength:
                        runData = ord(stream.read(1))
                        runLength = runData >> 1
                        runType = runData & 1
                        if runType == 0:
                            values.extend(stream.read(runLength))
                        else:
                            value = ord(stream.read(1))
                            values.extend([value] * runLength)

                for i, value in enumerate(values):
                    if correctedYStart < height and correctedXStart + i < width:
                        spanList[correctedYStart, correctedXStart + i] = value
            except struct.error:
                break

        image = [[None for _ in range(width)] for _ in range(height)]
        for y in range(height):
            for x in range(width):
                pixelData = spanList[y, x]
                if pixelData == 0xFF:
                    image[y][x] = (0, 0, 0, 0)
                else:
                    offset = 0x100 + (pixelData * 3)
                    r, g, b = palette_data[offset:offset+3]
                    image[y][x] = (min(r * 4, 255), min(g * 4, 255), min(b * 4, 255), 255)
        return image, width, height, MaxX, MaxY, OffsetX, OffsetY

    shape_index_offset = 0x80 + shape_id * 8
    shape_offset, shape_length = struct.unpack_from("<II", shapes_data, shape_index_offset)
    shpData = shapes_data[shape_offset:shape_offset + shape_length]

    numFrames = (struct.unpack_from("<I", shpData, 4)[0] - 4) // 4

    if frame_id > numFrames - 1:
        print("Frame does not exist")
        return

    frameOffset = struct.unpack_from("<I", shpData, 4 + frame_id * 4)[0]
    if frame_id < numFrames - 1:
        nextFrameOffset = struct.unpack_from("<I", shpData, 8 + (frame_id + 1) * 4)[0]
        frameLength = nextFrameOffset - frameOffset
    else:
        frameLength = shape_length - frameOffset

    pixel_data, width, height, maxX, maxY, offsetX, offsetY = extract_frame_pixels(shpData, frameOffset, frameLength)

    frame_data_list = [{
        'Shape ID': shape_id,
        'Number of Frames': numFrames,
        'Frame ID': frame_id,
        'Width': width,
        'Height': height,
        'Pixels': pixel_data,
    }]

    shapes_df = pd.concat([shapes_df, pd.DataFrame(frame_data_list)], ignore_index=True)
    return shapes_df


