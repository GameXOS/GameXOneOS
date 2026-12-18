# Optional authorized source-build integration only. Include only if the
# product's existing bootanimation producer has been explicitly removed
# from that product's build configuration. Never copy into a live system.
ifneq ($(filter %:system/media/bootanimation.zip,$(PRODUCT_COPY_FILES)),)
  $(error Existing system bootanimation producer: resolve the product configuration before including GameXOS)
endif
PRODUCT_COPY_FILES += vendor/gamexos/pc/prebuilts/GameXOS-PC-bootanimation.zip:system/media/bootanimation.zip
