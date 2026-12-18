#include "efi.h"
#include "media.h"
#include <assert.h>
#include <stdio.h>

static Media disk={.present=1,.block_size=4096,.last_block=16383};
static Media part={.present=1,.partition=1};
static Block blocks[]={{1,&disk},{1,&part}};
static Status locate(uint32_t kind,Guid *guid,void *key,uint64_t *size,void **h){
    assert(kind==2 && guid->a==0x964e5b21 && key==NULL);
    h[0]=&blocks[0]; h[1]=&blocks[1]; h[2]=NULL;
    *size=3*sizeof(void*);
    return 0;
}
static Status protocol(void *handle,Guid *guid,void **out){
    assert(guid->a==0x964e5b21);
    *out=handle;
    return !handle;
}
int main(void){
    Inventory r={0};
    struct Services bs={.locate=locate,.protocol=protocol};
    assert(inventory(&bs,&r));
    assert(r.disks==1 && r.partitions==1 && r.largest_mib==64 && r.unreadable==1);
    disk.last_block=UINT64_MAX;
    account(&r,&disk);
    disk.last_block=10; disk.block_size=513;
    account(&r,&disk);
    assert(r.disks==1 && r.unreadable==3);
    disk.present=0;
    account(&r,&disk);
    assert(r.absent==1);
    bs.locate=NULL;
    assert(!inventory(&bs,&r));
    puts("EFI block inventory tests passed");
}
