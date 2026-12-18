#include <stdint.h>
#include <stddef.h>
typedef uint64_t Status;
typedef struct { uint16_t scan, ch; } Key;
typedef struct Input { void *reset; Status (*read)(struct Input*,Key*); } Input;
typedef struct Output { void *reset; Status (*write)(struct Output*,const uint16_t*); } Output;
typedef struct { uint32_t a; uint16_t b,c; uint8_t d[8]; } Guid;
typedef struct { Guid guid; void *ptr; } Entry;
typedef struct {
    uint8_t header[24]; void *vendor; uint32_t rev;
    void *inHandle; Input *in; void *outHandle; Output *out;
    void *errHandle,*err,*runtime;
    struct Services {
        uint8_t header[24]; void *beforeMap[4];
        Status (*getMap)(uint64_t*,void*,uint64_t*,uint64_t*,uint32_t*);
        void *beforeHandle[11];
        Status (*protocol)(void*,Guid*,void**);
        void *beforeLocate[2];
        Status (*locate)(uint32_t,Guid*,void*,uint64_t*,void**);
        void *beforeLoad[2];
        Status (*load)(uint8_t,void*,void*,void*,uint64_t,void**);
        Status (*start)(void*,uint64_t*,uint16_t**);
        void *exit,*unload,*exitbs,*mono;
        Status (*stall)(uint64_t);
    } *boot;
    uint64_t count;
    Entry *entries;
} System;
_Static_assert(offsetof(System,boot)==96,"UEFI System Table");
_Static_assert(offsetof(System,entries)==112,"EFI ConfigurationTable");
_Static_assert(offsetof(struct Services,load)==200,"EFI LoadImage");
_Static_assert(offsetof(struct Services,stall)==248,"UEFI Stall");
#define say(str) t->out->write(t->out,(const uint16_t*)L##str)
_Static_assert(offsetof(struct Services,getMap)==56,"EFI GetMemoryMap");
_Static_assert(offsetof(struct Services,protocol)==152,"EFI HandleProtocol");
_Static_assert(offsetof(struct Services,locate)==176,"EFI LocateHandle");
