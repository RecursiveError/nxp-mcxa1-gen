import csv
import json
import re

RENAMES = {"INPUTMUX0": "TRIG"}

def main():
    metadata = {"$schema": "./schema.json", "$comment": "MCXA1XX baseline (A14x/A15x) metadata"}
    
    with open("mcxa15x/all_chips.csv", newline="", encoding="utf-8") as f:
        all_chips = list(csv.DictReader(f))
        metadata["chips"] = [ chip["Part Number"] for chip in all_chips ]
    
    with open("mcxa15x/Pinout.csv", newline="", encoding="utf-8") as f:
        pinout = list(csv.DictReader(f))
        metadata["pins"] = [{"name": pin['BGA112 Pin Name'], "supply": pin["I/O Supply"]} for pin in pinout if ( len(pin.get('BGA112 Pin Name', "NONE")) > 0 and pin.get('BGA112 Pin Name', "NONE")[0] == "P") ]
            
    with open("mcxa15x/_interrupts.json") as j:
        intr = dict(json.load(j))
        metadata["nvic_prio_bits"] = intr["nvic_prio_bits"] 
        metadata["interrupts"] = intr["interrupts"]
    
    with open("mcxa15x/_addresses.json") as j:
        addrs: dict = dict(json.load(j))

    with open("mcxa15x/DMA_Config.csv", newline="", encoding="utf-8") as f:
        dma = list(csv.DictReader(f))
        
    

    periferals: list[dict[str, object]] = list()
    for name, addr in addrs.items():
        block = re.sub(r"\d+$", "", name)
        peri_name = RENAMES.get(name, name)
        signals = list_signals(pinout, peri_name)
        mux = list_dma_mux(dma, name)
        to_add = {"name": name, "address": addr, "block": f"mcxa/{block}", "signals": signals}
        if(len(mux) != 0):
            to_add["dma_muxing"] = mux
        periferals.append(to_add)

    metadata["peripherals"] = periferals
    with open("MCXA1xx.json", "w") as j:
        json.dump(metadata, j, indent=2)

    
    



def list_signals(pinput: csv.DictReader, peri_name: str) -> list[dict[str,object]]:
    sig: dict[list] = dict()

    for pin in pinput:
        pin_name = pin['BGA112 Pin Name']
        if len(pin_name) < 1:
            continue
        elif pin_name[0] != 'P':
            continue

        maybe_analog = get_signal_name(peri_name, pin["ANALOG"])
        if maybe_analog:
            if maybe_analog not in sig:
                sig[maybe_analog] = list([{"pin": pin_name, "alt": 0}])
            else:
                sig[maybe_analog].append({"pin": pin_name, "alt": 0})
        
        for idx in range(0,12):
            maybe_alt = get_signal_name(peri_name, pin[f"ALT{idx}"])
            if maybe_alt:
                if maybe_alt not in sig:
                    sig[maybe_alt] = list([{"pin": pin_name, "alt": idx}])
                else:
                    sig[maybe_alt].append({"pin": pin_name, "alt": idx})
    
    ret: list[dict[str,object]] = list()
    for sig_name, pins in sig.items():
        ret.append({"name": sig_name, "pins": pins})
    return ret


def list_dma_mux(dmas: csv.DictReader, peri_name: str) -> list[dict[str,object]]:
    muxs:list[dict[str,object]] = list()
    lower_peri = peri_name.lower()
    for dma in dmas:
        dma_name = dma["Name"].lower()
        if( dma_name == lower_peri ):
            request = dma["DMA_Request"]
            slot = dma["Slot_Num"]
            instance = dma["Instance"]

            muxs.append({"signal": f"{peri_name}{clean_dma_request(request)}",
                         "mux": f"DMA{instance}",
                         "request": int(slot),
                        })
    return muxs


def clean_dma_request(dma_req: str) -> str:
    lower = dma_req.lower()
    if(lower == "dma request") or  (lower == "dma_request"):
        return ""
    
    parts: list[str] = re.split(r"[ _]+", lower)
    if(len(parts) == 0):
        return ""
    elif(len(parts)) < 2:
        return re.split(r"[ _]+", dma_req)[0]
    else:
        return "".join([part.capitalize() for part in parts])
    
        

    
        

            

    

def get_signal_name(peri_name: str, to_compare: str)-> str | None:
    lower_peri = peri_name.lower()
    all_cmp = to_compare.lower().split('/')
    for cmp in all_cmp:
        if(lower_peri in cmp):
            return cmp.split('_')[-1]
    return None


if __name__ == "__main__":
    main()