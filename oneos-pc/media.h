// Prefixes of EFI_BLOCK_IO_MEDIA and EFI_BLOCK_IO_PROTOCOL. No read/write callbacks.
typedef struct {
    uint32_t id;
    uint8_t removable,present,partition,readonly,cache;
    uint32_t block_size,alignment;
    uint64_t last_block;
} Media;
typedef struct { uint64_t revision; Media *media; } Block;
_Static_assert(offsetof(Media,block_size)==12,"BlockSize");
_Static_assert(offsetof(Media,last_block)==24,"LastBlock");

typedef struct {
    unsigned disks,partitions,absent,unreadable,removable,readonly;
    uint64_t largest_mib;
} Inventory;

static void account(Inventory *out,const Media *m){
    if(!m){ out->unreadable++; return; }
    if(!m->present){ out->absent++; return; }
    if(m->partition){ out->partitions++; return; }
    uint32_t b=m->block_size;
    if(b<512 || (b&(b-1)) || m->last_block>=UINT64_MAX/b){
        out->unreadable++;
        return;
    }
    uint64_t mib=((m->last_block+1)*b)>>20;
    if(mib>out->largest_mib) out->largest_mib=mib;
    out->disks++;
    if(m->removable) out->removable++;
    if(m->readonly) out->readonly++;
}

static int inventory(struct Services *bs,Inventory *out){
    Guid guid={0x964e5b21,0x6459,0x11d2,{0x8e,0x39,0,0xa0,0xc9,0x69,0x72,0x3b}};
    void *handles[128];
    uint64_t size=sizeof handles;
    if(!bs->locate || !bs->protocol || bs->locate(2,&guid,NULL,&size,handles) ||
       size>sizeof handles || !size || size%sizeof(void*)) return 0;
    for(unsigned i=0;i<size/sizeof(void*);i++){
        void *proto=NULL;
        Status rc=bs->protocol(handles[i],&guid,&proto);
        account(out,rc || !proto ? NULL : ((Block*)proto)->media);
    }
    return 1;
}
