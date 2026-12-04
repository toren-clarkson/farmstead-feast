package io.farmsteadfeast;

import net.minecraft.core.Direction;
import net.minecraft.world.Container;
import net.minecraft.world.WorldlyContainer;
import net.minecraft.world.item.ItemStack;
import org.bukkit.Location;
import org.bukkit.craftbukkit.CraftWorld;
import java.util.*;

/** Unsaved native hopper access to an existing authoritative station inventory. */
abstract class ContainerEndpoint extends net.minecraft.world.entity.decoration.ArmorStand implements WorldlyContainer {
    private final Location location;
    ContainerEndpoint(Location location){
        super(((CraftWorld)location.getWorld()).getHandle(),location.getX(),location.getY(),location.getZ());this.location=location.clone();
        setInvisible(true);setMarker(true);setNoGravity(true);getBukkitEntity().setInvulnerable(true);getBukkitEntity().setPersistent(false);
    }
    protected abstract Container contents();
    protected void sync(){}
    @Override public int getContainerSize(){return contents().getContainerSize();}
    @Override public boolean isEmpty(){sync();return contents().isEmpty();}
    @Override public ItemStack getItem(int slot){sync();return contents().getItem(slot);}
    @Override public ItemStack removeItem(int slot,int amount){sync();return contents().removeItem(slot,amount);}
    @Override public ItemStack removeItemNoUpdate(int slot){sync();return contents().removeItemNoUpdate(slot);}
    @Override public void setItem(int slot,ItemStack stack){sync();contents().setItem(slot,stack);}
    @Override public void setChanged(){contents().setChanged();}
    @Override public int getMaxStackSize(){return contents().getMaxStackSize();}
    @Override public void setMaxStackSize(int size){contents().setMaxStackSize(size);}
    @Override public boolean stillValid(net.minecraft.world.entity.player.Player player){return !isRemoved();}
    @Override public void clearContent(){contents().clearContent();}
    @Override public List<ItemStack> getContents(){sync();return contents().getContents();}
    @Override public void onOpen(org.bukkit.craftbukkit.entity.CraftHumanEntity player){contents().onOpen(player);}
    @Override public void onClose(org.bukkit.craftbukkit.entity.CraftHumanEntity player){contents().onClose(player);}
    @Override public List<org.bukkit.entity.HumanEntity> getViewers(){return contents().getViewers();}
    @Override public org.bukkit.inventory.InventoryHolder getOwner(){var owner=contents().getOwner();return owner!=null?owner:()->new org.bukkit.craftbukkit.inventory.CraftInventory(this);}
    @Override public Location getLocation(){return location.clone();}
    @Override public int[] getSlotsForFace(Direction face){return java.util.stream.IntStream.range(0,getContainerSize()).toArray();}
    @Override public boolean canPlaceItemThroughFace(int slot,ItemStack stack,Direction face){return canPlaceItem(slot,stack);}
    @Override public boolean canTakeItemThroughFace(int slot,ItemStack stack,Direction face){return canTakeItem(this,slot,stack);}
}
