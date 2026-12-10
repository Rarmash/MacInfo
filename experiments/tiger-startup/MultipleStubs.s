.text
.globl _main
_main:
    lis r12,ha16(Lexit_stub)
    addi r12,r12,lo16(Lexit_stub)
    li r3,0
    mtctr r12
    bctr

.section __TEXT,__probe_stub1,symbol_stubs,pure_instructions,4
Lputs_stub:
.indirect_symbol _puts
    trap

.section __TEXT,__probe_stub2,symbol_stubs,pure_instructions,4
Lexit_stub:
.indirect_symbol _exit
    trap
