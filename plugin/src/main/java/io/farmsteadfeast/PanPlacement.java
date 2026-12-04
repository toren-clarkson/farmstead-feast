package io.farmsteadfeast;

import net.minecraft.core.BlockPos;
import net.minecraft.core.Direction;
import net.minecraft.world.InteractionHand;
import net.minecraft.world.item.context.BlockPlaceContext;
import net.minecraft.world.phys.BlockHitResult;
import net.minecraft.world.phys.Vec3;
import org.bukkit.Bukkit;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.event.*;
import org.bukkit.event.block.*;
import org.bukkit.event.player.PlayerInteractEvent;
import org.bukkit.inventory.EquipmentSlot;

/** Use vanilla face/replaceability rules rather than stepping through the ray in half blocks. */
final class PanPlacement implements Listener {
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void pick(io.papermc.paper.event.player.PlayerPickEntityEvent event){
        var entity=event.getEntity();if(entity.getVehicle()!=null)entity=entity.getVehicle();if(!entity.getScoreboardTags().contains("farmstead_feast.pan"))return;
        event.setCancelled(true);var handle=((org.bukkit.craftbukkit.entity.CraftEntity)entity).getHandle();var data=handle.get(net.minecraft.core.component.DataComponents.CUSTOM_DATA);if(data==null)return;
        var saved=data.copyTag().getCompoundOrEmpty("ff").getCompoundOrEmpty("pan");
        var stack=net.minecraft.world.item.ItemStack.CODEC.parse(handle.registryAccess().createSerializationContext(net.minecraft.nbt.NbtOps.INSTANCE),saved).result().orElse(net.minecraft.world.item.ItemStack.EMPTY);
        if(!stack.isEmpty())Crates.pickItem(event.getPlayer(),CraftItemStack.asBukkitCopy(stack.copyWithCount(1)),event.getTargetSlot());
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=false)
    public void place(PlayerInteractEvent e){
        if(e.getAction()!=Action.RIGHT_CLICK_BLOCK||!e.getPlayer().isSneaking()||e.useItemInHand()==Event.Result.DENY)return;
        var stack=e.getItem();if(stack==null)return;
        var data=CraftItemStack.asNMSCopy(stack).get(net.minecraft.core.component.DataComponents.CUSTOM_DATA);
        if(data==null||!data.copyTag().getCompoundOrEmpty("cnk").getBooleanOr("pan",false))return;
        e.setUseItemInHand(Event.Result.DENY);e.setUseInteractedBlock(Event.Result.DENY);
        var player=e.getPlayer();var block=e.getClickedBlock();var point=e.getClickedPosition();
        var hit=point==null?new Vec3(block.getX()+.5,block.getY()+.5,block.getZ()+.5):new Vec3(block.getX()+point.getX(),block.getY()+point.getY(),block.getZ()+point.getZ());
        var context=new BlockPlaceContext(((CraftPlayer)player).getHandle(),e.getHand()==EquipmentSlot.HAND?InteractionHand.MAIN_HAND:InteractionHand.OFF_HAND,
            CraftItemStack.asNMSCopy(stack),new BlockHitResult(hit,Direction.valueOf(e.getBlockFace().name()),new BlockPos(block.getX(),block.getY(),block.getZ()),false));
        if(!context.canPlace()||!((CraftPlayer)player).getHandle().mayUseItemAt(context.getClickedPos(),context.getClickedFace(),context.getItemInHand()))return;
        var pos=context.getClickedPos();var target=block.getWorld().getBlockAt(pos.getX(),pos.getY(),pos.getZ());
        if(!player.getWorld().getWorldBorder().isInside(target.getLocation())||target.getY()<player.getWorld().getMinHeight()||target.getY()>=player.getWorld().getMaxHeight())return;
        if(player.getWorld().getNearbyEntities(target.getLocation().add(.5,.5,.5),.5,.5,.5).stream().anyMatch(entity->entity.getScoreboardTags().contains("cnk.block")))return;
        var nativePlayer=((CraftPlayer)player).getHandle();
        boolean canBuild=!nativePlayer.level().getServer().isUnderSpawnProtection((net.minecraft.server.level.ServerLevel)nativePlayer.level(),pos,nativePlayer);
        var placed=new BlockPlaceEvent(target,target.getState(),block,stack,player,canBuild,e.getHand());
        Bukkit.getPluginManager().callEvent(placed);if(placed.isCancelled()||!placed.canBuild())return;
        if(!target.isEmpty()&&target.getType()!=org.bukkit.Material.WATER)target.setType(org.bukkit.Material.AIR);
        String hand=e.getHand()==EquipmentSlot.HAND?"mainhand":"offhand";
        QuietCommands.run("execute as "+player.getUniqueId()+" at @s run function farmstead_feast:pan/held/place {x:"+(pos.getX()+.5)+",y:"+pos.getY()+",z:"+(pos.getZ()+.5)+",hand:\""+hand+"\",rotation:"+(Math.round(player.getYaw()/90f)*90f+180)+"}");
    }
}
