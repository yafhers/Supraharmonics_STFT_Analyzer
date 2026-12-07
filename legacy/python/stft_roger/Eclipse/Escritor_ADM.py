import argparse
import struct
import time
import mmap
import os
import random

# Constantes de registro DMA
S2MM_DMACR  = 0x30
S2MM_DMASR  = 0x34
S2MM_DA     = 0x48
S2MM_LENGTH = 0x58

PAGE_SIZE = 8980000
BUFFER_TOTAL = 40000*1024         # Tamaño reservado por buffer en DDR
BUFFER_BYTES = 8980000 * 4  # Ajusta según tu aplicación
FLAG_OFFSET_IN_BUFFER = BUFFER_BYTES    # offset del flag dentro del bloque de cada buffer
  
def dma_reg_read(dma, offset):
    dma.seek(offset)
    return struct.unpack("<I", dma.read(4))[0]

def dma_reg_write(dma, offset, value):
    dma.seek(offset)
    dma.write(struct.pack("<I", value))

def decode_dma_status(status):
    flags = []
    if status & 0x1000: flags.append("Idle")
    if status & 0x10:   flags.append("DMAIntErr")
    if status & 0x20:   flags.append("DMASlvErr")
    if status & 0x40:   flags.append("DMADecErr")
    if status & 0x80:   flags.append("SGIntErr")
    if status & 0x2:    flags.append("Err_Irq")
    if status & 0x1:    flags.append("Halted")
    if status & 0x4:    flags.append("Idle (redundant)")
    return ", ".join(flags) if flags else "No error"

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--dma', type=int, default=0, help='Numero de AXI DMA (0...3)')
    parser.add_argument('--axi_base_addr', type=lambda x: int(x,0), default=0x40400000, help='Base AXI DMA')
    parser.add_argument('--ddr_base_addr', type=lambda x: int(x,0), default=0x1ff00000, help='Base DDR')
    parser.add_argument('--buffers', type=int, default=2, help='Cantidad de buffers')
    parser.add_argument('--interval', type=float, default=1.0, help='Tiempo entre transfers (s)')
    args = parser.parse_args()

    print(f"Configurando DMA{args.dma}:")
    print(f"  AXI base      : 0x{args.axi_base_addr:X}")
    print(f"  DDR base      : 0x{args.ddr_base_addr:X}")
    print(f"  Buffers       : {args.buffers}")


    


    # Abrimos registros DMA
    with open("/dev/mem", "r+b") as f_mem:
        dma = mmap.mmap(f_mem.fileno(), 0x10000, offset=args.axi_base_addr)

        # Abrimos buffer DDR (memoria reservada del kernel vía tu driver /dev/dma_bufferXX, pero aquí hacemos por /dev/mem directamente)
        # Para pruebas rápidas, podemos usar /dev/mem. Mejor asegurate de tener permisos root y de solo acceder tu zona reservada.
        # Para uso final: acceder vía /dev/dma_bufferX (más seguro y portable)
        ddr_map = mmap.mmap(f_mem.fileno(), args.buffers * BUFFER_TOTAL, offset=args.ddr_base_addr)
        print("Iniciando transferencia DMA...")
        buffer_idx = 0
        while True:
            
            buffer_base = args.ddr_base_addr + buffer_idx * BUFFER_TOTAL
            flag_addr   = buffer_base + FLAG_OFFSET_IN_BUFFER
            data_addr   = buffer_base
            print(f"DMA{args.dma} buffer {buffer_idx}: data @ 0x{data_addr:08X}, flag @ 0x{flag_addr:08X}")
            # 1. Esperar a que el flag esté en 0 (vacío)
            ddr_map.seek(flag_addr - args.ddr_base_addr)
            while ddr_map.read_byte() != 0:
                time.sleep(0.001)
                ddr_map.seek(flag_addr - args.ddr_base_addr)
                print(f"DMA{args.dma} buffer {buffer_idx}: esperando flag=0...")

            # Opcional: imprime hash/chequeo, o los primeros bytes
            #print(f"Buffer {buffer_idx} @ 0x{data_addr:08X} preparado")

            # --- Arranca transferencia
            print(f"DMA{args.dma} buffer {buffer_idx}: iniciando transferencia...")
            dma_reg_write(dma, S2MM_DMACR, 0x4)      # Reset canal
            time.sleep(0.001)
            dma_reg_write(dma, S2MM_DMACR, 0x0)      # Limpia canal
            time.sleep(0.001)
            
            # <<< --- HABILITAR INTERRUPCIÓN ---
            #ctrl = dma_reg_read(dma, S2MM_DMACR)
            #ctrl |= (1 << 12) | (1 << 14)          # Set IOC_IrqEn y ERR_IrqEn
            #dma_reg_write(dma, S2MM_DMACR, ctrl)
            # <<< --- ---
            

            dma_reg_write(dma, S2MM_DA, data_addr)   # Dirección destino
            dma_reg_write(dma, S2MM_DMACR, 0x1)      # Habilita canal S2MM
            dma_reg_write(dma, S2MM_LENGTH, BUFFER_BYTES)  # Lanza transfer (length)

            # Espera hasta transfer "Idle" o error
            start = time.time()
            TIMEOUT = 20.0
            transfer_completa = False
            hubo_error = False
            while True:
                status = dma_reg_read(dma, S2MM_DMASR)
                if status & 0x1000:    # Idle = transferencia terminada
                    print(f"DMA{args.dma} buffer {buffer_idx}: Transfer COMPLETA.")
                    transfer_completa = True
                    break
                if status & 0xF0:      # Error bits
                    print(f"DMA{args.dma} buffer {buffer_idx}: ERROR en transferencia! S2MM_DMASR: 0x{status:08X} [{decode_dma_status(status)}]")
                    hubo_error = True
                    break
                if time.time() - start > TIMEOUT:
                    print(f"DMA{args.dma} buffer {buffer_idx}: TIMEOUT esperando transferencia.")
                    break

            # 4. Marcar flag de buffer como "listo" (1)
            if transfer_completa:
                
                dma_reg_write(dma, S2MM_DMASR, 1 << 12)  # Escribe 1 en bit 12 para "clear" IOC_IRQ
                ddr_map.seek(flag_addr - args.ddr_base_addr)
                ddr_map.write_byte(1)

                buffer_idx = (buffer_idx + 1) % args.buffers
            else:
                # Aquí puedes dejar el flag como 0, o poner otro valor (2=timeout, 3=error), o simplemente esperar
                # Espera a que el ADC se reactive, bloqueando aquí
                print(f"DMA{args.dma}: Esperando reactivación del ADC...")
                # Opcionalmente lee el GPIO de enable aquí, o espera un tiempo antes de intentar de nuevo
                
                time.sleep(0.001)    
                

            if args.interval > 0:
                time.sleep(args.interval)

        ddr_map.close()
        dma.close()

if __name__ == '__main__':
    main()