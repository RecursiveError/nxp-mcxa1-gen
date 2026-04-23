#generate _vector.rs

import json


def main():
    with open("mcxa15x/_interrupts.json") as j:
        intr = dict(json.load(j))
    
    vector_file = open("_vectors.rs", "w")

    #gen handlers
    vector_file.write("\nunsafe extern \"C\" {\n")
    for isr, _ in intr["interrupts"].items():
        if("reserved" in isr.lower()):
            continue
        vector_file.write(f"  fn {isr}();\n")
    vector_file.write("}\n")

    #gen vtable
    vector_file.write(
        """
pub union Vector {
    _handler: unsafe extern "C" fn(),
    _reserved: u32,
}
#[unsafe(link_section = ".vector_table.interrupts")]
#[unsafe(no_mangle)]
pub static __INTERRUPTS: [Vector; 89] = [
        """)
    
    last_num = 0
    for isr, idx in intr["interrupts"].items():
        if idx > last_num + 1:
            for _ in range(0, (idx-1)-last_num):
                vector_file.write("  Vector { _reserved: 0 },\n")
        last_num = idx
        if("reserved" in isr.lower()):
            vector_file.write("  Vector { _reserved: 0 },\n")
        else:
            vector_file.write(f"  Vector {{ _handler: {isr} }},\n")
    
    vector_file.write("];\n")
    vector_file.flush()
    vector_file.close()
    
if __name__ == "__main__":
    main()