import os
import random
import sdl2
import sdl2.ext
from sdl2 import SDL_PIXELFORMAT_BGRA8888, SDL_TEXTUREACCESS_STREAMING, SDL_WINDOW_SHOWN
import ctypes
import time


class Chip8:

    def __init__(self):
        # declare variables
        self.registers = [0] * 16
        self.memory = [0] * 4096
        self.index = 0
        self.pc = 0x200
        self.stack = [0] * 16
        self.sp = 0
        self.delayTimer = 0
        self.soundTimer = 0
        self.keypad = [0] * 16
        self.video = [0] * 2048
        self.opcode = 0
        self.start_address = 0x200
        self.fontset_size = 80
        self.fontset = [
            0xF0, 0x90, 0x90, 0x90, 0xF0, # 0
            0x20, 0x60, 0x20, 0x20, 0x70, # 1
            0xF0, 0x10, 0xF0, 0x80, 0xF0, # 2
            0xF0, 0x10, 0xF0, 0x10, 0xF0, # 3
            0x90, 0x90, 0xF0, 0x10, 0x10, # 4
            0xF0, 0x80, 0xF0, 0x10, 0xF0, # 5
            0xF0, 0x80, 0xF0, 0x90, 0xF0, # 6
            0xF0, 0x10, 0x20, 0x40, 0x40, # 7
            0xF0, 0x90, 0xF0, 0x90, 0xF0, # 8
            0xF0, 0x90, 0xF0, 0x10, 0xF0, # 9
            0xF0, 0x90, 0xF0, 0x90, 0x90, # A
            0xE0, 0x90, 0xE0, 0x90, 0xE0, # B
            0xF0, 0x80, 0x80, 0x80, 0xF0, # C
            0xE0, 0x90, 0x90, 0x90, 0xE0, # D
            0xF0, 0x80, 0xF0, 0x80, 0xF0, # E
            0xF0, 0x80, 0xF0, 0x80, 0x80 # F
        ]
        self.fontset_start_address = 0x50
        self.VIDEO_WIDTH = 64
        self.VIDEO_HEIGHT = 32

        #self.pc = self.start_address

        randByte = random.randint(0, 255)
        for i in range(self.fontset_size):
            self.memory[self.fontset_start_address + i] = self.fontset[i]

        self.table = [self.OP_NULL] * 0x10
        self.table0 = [self.OP_NULL] * 0x10
        self.table8 = [self.OP_NULL] * 0x10
        self.tableE = [self.OP_NULL] * 0x10
        self.tableF = [self.OP_NULL] * 0x100


        # function pointer table
        self.table[0x0] = self.Table0
        self.table[0x1] = self.OP_1nnn
        self.table[0x2] = self.OP_2nnn
        self.table[0x3] = self.OP_3xkk
        self.table[0x4] = self.OP_4xkk
        self.table[0x5] = self.OP_5xy0
        self.table[0x6] = self.OP_6xkk
        self.table[0x7] = self.OP_7xkk
        self.table[0x8] = self.Table8
        self.table[0x9] = self.OP_9xy0
        self.table[0xA] = self.OP_Annn
        self.table[0xB] = self.OP_Bnnn
        self.table[0xC] = self.OP_Cxkk
        self.table[0xD] = self.OP_Dxyn
        self.table[0xE] = self.TableE
        self.table[0xF] = self.TableF

        for i in range(0xE):
            self.table0[i] = self.OP_NULL
            self.table8[i] = self.OP_NULL
            self.tableE[i] = self.OP_NULL

        self.table0[0x0] = self.OP_00E0
        self.table0[0xE] = self.OP_00EE

        self.table8[0x0] = self.OP_8xy0
        self.table8[0x1] = self.OP_8xy1
        self.table8[0x2] = self.OP_8xy2
        self.table8[0x3] = self.OP_8xy3
        self.table8[0x4] = self.OP_8xy4
        self.table8[0x5] = self.OP_8xy5
        self.table8[0x6] = self.OP_8xy6
        self.table8[0x7] = self.OP_8xy7
        self.table8[0xE] = self.OP_8xyE

        self.tableE[0x1] = self.OP_ExA1
        self.tableE[0xE] = self.OP_Ex9E

        for i in range(0x65 + 1):
            self.tableF[i] = self.OP_NULL

        self.tableF[0x07] = self.OP_Fx07
        self.tableF[0x0A] = self.OP_Fx0A
        self.tableF[0x15] = self.OP_Fx15
        self.tableF[0x18] = self.OP_Fx18
        self.tableF[0x1E] = self.OP_Fx1E
        self.tableF[0x29] = self.OP_Fx29
        self.tableF[0x33] = self.OP_Fx33
        self.tableF[0x55] = self.OP_Fx55
        self.tableF[0x65] = self.OP_Fx65

    # loading ROM
    def load_rom(self, filename):
        # open file as binary
        with open(filename, 'rb') as file:
            buffer = file.read()

            size = len(buffer)

            for i in range(size):
                self.memory[i + self.start_address] = buffer[i]

    def rand_byte(self):
        return random.randint(0, 255)

    def Table0(self):
        self.table0[self.opcode & 0x000F]()

    def Table8(self):
        self.table8[self.opcode & 0x000F]()

    def TableE(self):
        self.tableE[self.opcode & 0x000F]()

    def TableF(self):
        self.tableF[self.opcode & 0x00FF]()

    def OP_NULL(self):
        pass

    # FDE cycle
    def cycle(self):
        # Fetch
        self.opcode = (self.memory[self.pc] << 8) | self.memory[self.pc + 1]

        # increment pc
        self.pc += 2

        # Decode and execute
        self.table[(self.opcode & 0xF000) >> 12]()

        # decrement delay timer if set
        if self.delayTimer > 0:
            self.delayTimer -= 1

        # same for sound timer
        if self.soundTimer > 0:
            self.soundTimer -= 1

    # clear the display
    def OP_00E0(self):
        self.video = [0] * 2048

    # Return from a subroutine
    def OP_00EE(self):
        self.sp -= 1
        self.pc = self.stack[self.sp]

    # Jump to location nnn
    def OP_1nnn(self):
        address = self.opcode & 0x0FFF
        self.pc = address

    # Call subroutine at nnn
    def OP_2nnn(self):

        address = self.opcode & 0x0FFF
        self.stack[self.sp] = self.pc
        self.sp += 1
        self.pc = address

    # Skip next instruction if Vx == kk
    def OP_3xkk(self):
        Vx = (self.opcode & 0x0F00) >> 8
        byte = self.opcode & 0x00FF

        if self.registers[Vx] == byte:
            self.pc += 2

    # Skip next instruction if Vx != kk
    def OP_4xkk(self):
        Vx = (self.opcode & 0x0F00) >> 8
        byte = self.opcode & 0x00FF

        if self.registers[Vx] != byte:
            self.pc += 2

    # Skip next instruction if Vx == Vy
    def OP_5xy0(self):
        Vx = (self.opcode & 0x0F00) >> 8
        Vy = (self.opcode & 0x00F0) >> 4

        if self.registers[Vx] == self.registers[Vy]:
            self.pc += 2

    # Set Vx = kk
    def OP_6xkk(self):
        Vx = (self.opcode & 0x0F00) >> 8
        byte = self.opcode & 0x00FF

        self.registers[Vx] = byte

    # Set Vx += byte
    def OP_7xkk(self):
        Vx = (self.opcode & 0x0F00) >> 8
        byte = self.opcode & 0x00FF

        self.registers[Vx] = (self.registers[Vx] + byte) & 0xFF

    # Set Vx = Vy
    def OP_8xy0(self):
        Vx = (self.opcode & 0x0F00) >> 8
        Vy = (self.opcode & 0x00F0) >> 4

        self.registers[Vx] = self.registers[Vy]

    # set Vx = Vx OR Vy
    def OP_8xy1(self):
        Vx = (self.opcode & 0x0F00) >> 8
        Vy = (self.opcode & 0x00F0) >> 4

        self.registers[Vx] |= self.registers[Vy]

    # set Vx = Vx AND Vy
    def OP_8xy2(self):
        Vx = (self.opcode & 0x0F00) >> 8
        Vy = (self.opcode & 0x00F0) >> 4

        self.registers[Vx] &= self.registers[Vy]

    # set Vx = Vx XOR Vy
    def OP_8xy3(self):
        Vx = (self.opcode & 0x0F00) >> 8
        Vy = (self.opcode & 0x00F0) >> 4

        self.registers[Vx] ^= self.registers[Vy]

    # Set Vx = Vx + Vy, set VF = carry
    def OP_8xy4(self):
        Vx = (self.opcode & 0x0F00) >> 8
        Vy = (self.opcode & 0x00F0) >> 4

        sum = self.registers[Vx] + self.registers[Vy]

        if sum > 255:
            self.registers[0xF] = 1
        else:
            self.registers[0xF] = 0

        self.registers[Vx] = sum & 0xFF

    # Set Vx = Vx - Vy, set VF = NOT borrow
    def OP_8xy5(self):
        Vx = (self.opcode & 0x0F00) >> 8
        Vy = (self.opcode & 0x00F0) >> 4

        if self.registers[Vx] >= self.registers[Vy]:
            self.registers[0xF] = 1
        else:
            self.registers[0xF] = 0

        self.registers[Vx] = (self.registers[Vx] - self.registers[Vy]) & 0xFF

    # Set Vx = Vx SHR 1
    def OP_8xy6(self):
        Vx = (self.opcode & 0x0F00) >> 8

        self.registers[0xF] = (self.registers[Vx] & 0x1)

        self.registers[Vx] >>= 1

    # Set Vx = Vy - Vx, set VF = NOT borrow
    def OP_8xy7(self):
        Vx = (self.opcode & 0x0F00) >> 8
        Vy = (self.opcode & 0x00F0) >> 4

        if self.registers[Vy] > self.registers[Vx]:
            self.registers[0xF] = 1
        else:
            self.registers[0xF] = 0

        self.registers[Vx] = self.registers[Vy] - self.registers[Vx]

    # Set Vx = Vx SHL 1
    def OP_8xyE(self):
        Vx = (self.opcode & 0x0F00) >> 8

        # save MSB in VF
        self.registers[0xF] = (self.registers[Vx] & 0x80) >> 7

        self.registers[Vx] = (self.registers[Vx] << 1) & 0xFF

    # skip next instruction if Vx != Vy
    def OP_9xy0(self):
        Vx = (self.opcode & 0x0F00) >> 8
        Vy = (self.opcode & 0x00F0) >> 4

        if self.registers[Vx] != self.registers[Vy]:
            self.pc += 2

    # Set I = nnn
    def OP_Annn(self):
        address = self.opcode & 0x0FFF

        self.index = address

    # Jump to location nnn + V0
    def OP_Bnnn(self):
        address = self.opcode & 0x0FFF

        self.pc = self.registers[0] + address

    # set Vx = random byte and kk
    def OP_Cxkk(self):

        Vx = (self.opcode & 0x0F00) >> 8
        byte = self.opcode & 0x00FF

        self.registers[Vx] = self.rand_byte() & byte

    # Display n-byte sprite starting at memory location I at (Vx, Vy),
    # set VF = collision.
    def OP_Dxyn(self):
        Vx = (self.opcode & 0x0F00) >> 8
        Vy = (self.opcode & 0x00F0) >> 4
        height = self.opcode & 0x000F

        xPos = self.registers[Vx] % self.VIDEO_WIDTH
        yPos = self.registers[Vy] % self.VIDEO_HEIGHT

        self.registers[0xF] = 0

        for i in range(height): # row
            sprite_byte = self.memory[self.index + i]

            for j in range(8): # col
                sprite_pixel = sprite_byte & (0x80 >> j)
                temp = (yPos + i) * self.VIDEO_WIDTH + (xPos + j)
                x = xPos + j
                y = yPos + i

                if x >= self.VIDEO_WIDTH or y >= self.VIDEO_HEIGHT:
                    continue

                temp = y * self.VIDEO_WIDTH + x
                screen_pixel = self.video[temp]

                # sprite pixel is on
                if sprite_pixel:
                    # screen pixel is also on therefore collision
                    if screen_pixel == 0xFFFFFFFF:
                        self.registers[0xF] = 1

                    self.video[temp] ^= 0xFFFFFFFF

    # Skip next instruction if key with value of Vx is pressed
    def OP_Ex9E(self):
        Vx = (self.opcode & 0x0F00) >> 8

        key = self.registers[Vx]

        if self.keypad[key]:
            self.pc += 2

    # skip the next instruction if key with the value of Vx
    # is not pressed
    def OP_ExA1(self):
        Vx = (self.opcode & 0x0F00) >> 8

        key = self.registers[Vx]

        if not self.keypad[key]:
            self.pc += 2

    # Set Vx = delay timer value
    def OP_Fx07(self):
        Vx = (self.opcode & 0x0F00) >> 8

        self.registers[Vx] = self.delayTimer

    # Wait for a key press, store the value of the
    # key in Vx
    def OP_Fx0A(self):
        Vx = (self.opcode & 0x0F00) >> 8

        if self.keypad[0]:
            self.registers[Vx] = 0
        elif self.keypad[1]:
            self.registers[Vx] = 1
        elif self.keypad[2]:
            self.registers[Vx] = 2
        elif self.keypad[3]:
            self.registers[Vx] = 3
        elif self.keypad[4]:
            self.registers[Vx] = 4
        elif self.keypad[5]:
            self.registers[Vx] = 5
        elif self.keypad[6]:
            self.registers[Vx] = 6
        elif self.keypad[7]:
            self.registers[Vx] = 7
        elif self.keypad[8]:
            self.registers[Vx] = 8
        elif self.keypad[9]:
            self.registers[Vx] = 9
        elif self.keypad[10]:
            self.registers[Vx] = 10
        elif self.keypad[11]:
            self.registers[Vx] = 11
        elif self.keypad[12]:
            self.registers[Vx] = 12
        elif self.keypad[13]:
            self.registers[Vx] = 13
        elif self.keypad[14]:
            self.registers[Vx] = 14
        elif self.keypad[15]:
            self.registers[Vx] = 15
        else:
            self.pc -= 2

    # set delay timer to Vx
    def OP_Fx15(self):
        Vx = (self.opcode & 0x0F00) >> 8

        self.delayTimer = self.registers[Vx]

    # set sound timer to Vx
    def OP_Fx18(self):
        Vx = (self.opcode & 0x0F00) >> 8

        self.soundTimer = self.registers[Vx]

    # set I += Vx
    def OP_Fx1E(self):
        Vx = (self.opcode & 0x0F00) >> 8

        self.index += self.registers[Vx]

    # set I = location of sprite for digit Vx.
    def OP_Fx29(self):
        Vx = (self.opcode & 0x0F00) >> 8
        digit = self.registers[Vx]

        self.index = self.fontset_start_address + (5 * digit)

    # The interpreter takes the decimal value of Vx,
    # and places the hundreds digit in memory at location in I,
    # the tens digit at location I+1, and the ones digit at location I+2.
    def OP_Fx33(self):
        Vx = (self.opcode & 0x0F00) >> 8
        value = self.registers[Vx]

        # One place
        self.memory[self.index + 2] = value % 10
        value //= 10

        # ten place
        self.memory[self.index + 1] = value % 10
        value //= 10

        # hundred place
        self.memory[self.index] = value % 10

    # Store registers V0 through Vx in memory starting at location I.
    def OP_Fx55(self):
        Vx = (self.opcode & 0x0F00) >> 8

        for i in range(Vx + 1):
            self.memory[self.index + i] = self.registers[i]

    # Read registers V0 through Vx from memory starting at location I.
    def OP_Fx65(self):
        Vx = (self.opcode & 0x0F00) >> 8

        for i in range(Vx + 1):
            self.registers[i] = self.memory[self.index + i]

class Platform:

    def __init__(self, title, windowWidth, windowHeight, textureWidth, textureHeight):
        self.windowWidth = windowWidth
        self.windowHeight = windowHeight
        self.textureWidth = textureWidth
        self.textureHeight = textureHeight
        self.title = title

        # initialize sdl2
        sdl2.SDL_Init(sdl2.SDL_INIT_VIDEO)
        self.window = sdl2.SDL_CreateWindow(self.title.encode('utf-8'), sdl2.SDL_WINDOWPOS_CENTERED, sdl2.SDL_WINDOWPOS_CENTERED, windowWidth, windowHeight, SDL_WINDOW_SHOWN)
        self.renderer = sdl2.SDL_CreateRenderer(self.window, -1, sdl2.SDL_RENDERER_ACCELERATED)
        self.texture = sdl2.SDL_CreateTexture(
            self.renderer, SDL_PIXELFORMAT_BGRA8888, SDL_TEXTUREACCESS_STREAMING, textureWidth, textureHeight
        )

    def close(self):
        sdl2.SDL_DestroyTexture(self.texture)
        sdl2.SDL_DestroyRenderer(self.renderer)
        sdl2.SDL_DestroyWindow(self.window)
        sdl2.SDL_Quit()

    def update(self, buffer, pitch):
        buffer = (ctypes.c_uint32 * len(buffer))(*buffer)
        sdl2.SDL_UpdateTexture(self.texture, None, buffer, pitch)
        sdl2.SDL_RenderClear(self.renderer)
        sdl2.SDL_RenderCopy(self.renderer, self.texture, None, None)
        sdl2.SDL_RenderPresent(self.renderer)

    def process_input(self, keys):
        self.quit = False
        event = sdl2.SDL_Event()

        while sdl2.SDL_PollEvent(ctypes.byref(event)) != 0:
            if event.type == sdl2.SDL_QUIT:
                self.quit = True
            if event.type == sdl2.SDL_KEYDOWN:
                match event.key.keysym.sym:
                    case sdl2.SDLK_ESCAPE:
                        self.quit = True
                    case sdl2.SDLK_x:
                        keys[0] = 1
                    case sdl2.SDLK_1:
                        keys[1] = 1
                    case sdl2.SDLK_2:
                        keys[2] = 1
                    case sdl2.SDLK_3:
                        keys[3] = 1
                    case sdl2.SDLK_q:
                        keys[4] = 1
                    case sdl2.SDLK_w:
                        keys[5] = 1
                    case sdl2.SDLK_e:
                        keys[6] = 1
                    case sdl2.SDLK_a:
                        keys[7] = 1
                    case sdl2.SDLK_s:
                        keys[8] = 1
                    case sdl2.SDLK_d:
                        keys[9] = 1
                    case sdl2.SDLK_z:
                        keys[0xA] = 1
                    case sdl2.SDLK_c:
                        keys[0xB] = 1
                    case sdl2.SDLK_4:
                        keys[0xC] = 1
                    case sdl2.SDLK_r:
                        keys[0xD] = 1
                    case sdl2.SDLK_f:
                        keys[0xE] = 1
                    case sdl2.SDLK_v:
                        keys[0xF] = 1
            if event.type == sdl2.SDL_KEYUP:
                match event.key.keysym.sym:
                    case sdl2.SDLK_x:
                        keys[0] = 0
                    case sdl2.SDLK_1:
                        keys[1] = 0
                    case sdl2.SDLK_2:
                        keys[2] = 0
                    case sdl2.SDLK_3:
                        keys[3] = 0
                    case sdl2.SDLK_q:
                        keys[4] = 0
                    case sdl2.SDLK_w:
                        keys[5] = 0
                    case sdl2.SDLK_e:
                        keys[6] = 0
                    case sdl2.SDLK_a:
                        keys[7] = 0
                    case sdl2.SDLK_s:
                        keys[8] = 0
                    case sdl2.SDLK_d:
                        keys[9] = 0
                    case sdl2.SDLK_z:
                        keys[0xA] = 0
                    case sdl2.SDLK_c:
                        keys[0xB] = 0
                    case sdl2.SDLK_4:
                        keys[0xC] = 0
                    case sdl2.SDLK_r:
                        keys[0xD] = 0
                    case sdl2.SDLK_f:
                        keys[0xE] = 0
                    case sdl2.SDLK_v:
                        keys[0xF] = 0

        return self.quit

def main(video_scale, cycle_delay, rom_filename):

    video_width = 64
    video_height = 32

    platform = Platform(
        "Chip-8",
        video_width * video_scale,
        video_height * video_scale,
        video_width,
        video_height
    )

    chip8 = Chip8()
    chip8.load_rom(rom_filename)

    video_pitch = video_width * 4

    last_cycle_time  = time.perf_counter()
    quits = False

    try:
        while not quits:
            quits = platform.process_input(chip8.keypad)
            current_time = time.perf_counter()

            dt = (current_time - last_cycle_time) * 1000.0

            if dt > cycle_delay:
                last_cycle_time = current_time
                chip8.cycle()
                platform.update(chip8.video, video_pitch)
    finally:
        platform.close()

if __name__ == "__main__":
    main(10, 4, "tetris.ch8")
