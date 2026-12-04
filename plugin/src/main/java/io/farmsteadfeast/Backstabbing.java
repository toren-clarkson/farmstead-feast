package io.farmsteadfeast;

import net.minecraft.core.registries.Registries;
import net.minecraft.core.component.DataComponents;
import net.minecraft.util.RandomSource;
import net.minecraft.world.item.Items;
import net.minecraft.world.item.enchantment.EnchantmentHelper;
import net.minecraft.world.item.enchantment.EnchantmentInstance;
import org.bukkit.*;
import org.bukkit.craftbukkit.entity.CraftPlayer;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.enchantments.*;
import org.bukkit.entity.LivingEntity;
import org.bukkit.event.*;
import org.bukkit.event.enchantment.*;
import org.bukkit.event.entity.EntityDamageByEntityEvent;
import org.bukkit.event.inventory.PrepareAnvilEvent;
import org.bukkit.inventory.ItemStack;
import java.util.*;

/** Native enchantment menus retain their seed, prices and canonical knife identity. */
final class Backstabbing implements Listener {
    static final NamespacedKey KEY=new NamespacedKey("farmstead_feast","backstabbing");
    private boolean calculatingAnvil;
    private boolean knife(ItemStack stack){if(stack==null||stack.isEmpty())return false;var data=CraftItemStack.asNMSCopy(stack).get(DataComponents.CUSTOM_DATA);return data!=null&&data.copyTag().getCompoundOrEmpty("cnk").getBooleanOr("knife",false);}
    private Enchantment enchantment(){return Registry.ENCHANTMENT.get(KEY);}
    private ItemStack generated(ItemStack stack){
        if(stack==null||stack.isEmpty()||knife(stack)||!stack.containsEnchantment(enchantment()))return stack;
        var copy=stack.clone();copy.removeEnchantment(enchantment());return copy;
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void loot(org.bukkit.event.world.LootGenerateEvent event){
        event.setLoot(event.getLoot().stream().map(this::generated).toList());
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void spawn(org.bukkit.event.entity.CreatureSpawnEvent event){
        var equipment=event.getEntity().getEquipment();if(equipment==null)return;for(var slot:org.bukkit.inventory.EquipmentSlot.values())if(slot!=org.bukkit.inventory.EquipmentSlot.BODY&&slot!=org.bukkit.inventory.EquipmentSlot.SADDLE)equipment.setItem(slot,generated(equipment.getItem(slot)));
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void trade(org.bukkit.event.entity.VillagerAcquireTradeEvent event){
        var recipe=event.getRecipe();var result=generated(recipe.getResult());if(result.equals(recipe.getResult()))return;
        var replacement=new org.bukkit.inventory.MerchantRecipe(result,recipe.getUses(),recipe.getMaxUses(),recipe.hasExperienceReward(),recipe.getVillagerExperience(),recipe.getPriceMultiplier(),recipe.getDemand(),recipe.getSpecialPrice());replacement.setIngredients(recipe.getIngredients());event.setRecipe(replacement);
    }
    private Enchantment bukkit(EnchantmentInstance entry){return Registry.ENCHANTMENT.get(NamespacedKey.fromString(entry.enchantment().unwrapKey().orElseThrow().identifier().toString()));}
    private List<EnchantmentInstance> choices(org.bukkit.entity.Player player,ItemStack item,int slot,int cost,RandomSource random){
        var actor=((CraftPlayer)player).getHandle();var menu=(net.minecraft.world.inventory.EnchantmentMenu)actor.containerMenu;random.setSeed(menu.getEnchantmentSeed()+slot);
        boolean knife=knife(item);var stack=CraftItemStack.asNMSCopy(item);var registry=actor.registryAccess().lookupOrThrow(Registries.ENCHANTMENT);
        var options=registry.getOrThrow(net.minecraft.tags.EnchantmentTags.IN_ENCHANTING_TABLE).stream().filter(holder->{String id=holder.unwrapKey().orElseThrow().identifier().toString();return (!id.equals(KEY.toString())||knife||stack.is(Items.BOOK))&&(!knife||!id.equals("minecraft:sweeping_edge"));});
        var selected=EnchantmentHelper.selectEnchantment(random,stack,cost,options);if(stack.is(Items.BOOK)&&selected.size()>1)selected.remove(random.nextInt(selected.size()));return selected;
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void prepare(PrepareItemEnchantEvent event){
        if(!(((CraftPlayer)event.getEnchanter()).getHandle().containerMenu instanceof net.minecraft.world.inventory.EnchantmentMenu menu))return;
        for(int slot=0;slot<3;slot++){
            int cost=menu.costs[slot];if(cost==0)continue;var random=RandomSource.create();var selected=choices(event.getEnchanter(),event.getItem(),slot,cost,random);
            if(selected.isEmpty()){event.getOffers()[slot]=null;menu.enchantClue[slot]=-1;menu.levelClue[slot]=-1;}
            else{var clue=selected.get(random.nextInt(selected.size()));event.getOffers()[slot]=new EnchantmentOffer(bukkit(clue),clue.level(),cost);menu.enchantClue[slot]=((CraftPlayer)event.getEnchanter()).getHandle().registryAccess().lookupOrThrow(Registries.ENCHANTMENT).getId(clue.enchantment().value());menu.levelClue[slot]=clue.level();}
        }
    }
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void enchant(EnchantItemEvent event){
        if(!(((CraftPlayer)event.getEnchanter()).getHandle().containerMenu instanceof net.minecraft.world.inventory.EnchantmentMenu))return;
        var selected=choices(event.getEnchanter(),event.getItem(),event.whichButton(),event.getExpLevelCost(),RandomSource.create());event.getEnchantsToAdd().clear();for(var choice:selected)event.getEnchantsToAdd().put(bukkit(choice),choice.level());
    }
    @EventHandler(priority=EventPriority.HIGH) public void anvil(PrepareAnvilEvent event){
        if(calculatingAnvil||!(event.getView().getPlayer() instanceof org.bukkit.entity.Player player))return;
        var left=event.getInventory().getFirstItem();var right=event.getInventory().getSecondItem();if(left==null||right==null||left.getType()==Material.ENCHANTED_BOOK)return;
        var forbidden=knife(left)?Enchantment.SWEEPING_EDGE:enchantment();if(forbidden==null)return;right=right.clone();boolean changed;
        if(right.getItemMeta() instanceof org.bukkit.inventory.meta.EnchantmentStorageMeta stored){changed=stored.removeStoredEnchant(forbidden);if(changed)right.setItemMeta(stored);}else{changed=right.containsEnchantment(forbidden);if(changed)right.removeEnchantment(forbidden);}
        if(!changed||!(((CraftPlayer)player).getHandle().containerMenu instanceof net.minecraft.world.inventory.AnvilMenu menu))return;
        calculatingAnvil=true;
        try{
            // Reuse native combination/pricing without ever editing the player's input stacks.
            var probe=new net.minecraft.world.inventory.AnvilMenu(-1,((CraftPlayer)player).getHandle().getInventory());probe.maximumRepairCost=menu.maximumRepairCost;probe.bypassEnchantmentLevelRestriction=menu.bypassEnchantmentLevelRestriction;probe.itemName=menu.itemName;
            probe.getSlot(0).set(CraftItemStack.asNMSCopy(left));probe.getSlot(1).set(CraftItemStack.asNMSCopy(right));probe.createResult();var result=probe.getSlot(2).getItem();event.setResult(result.isEmpty()?null:CraftItemStack.asBukkitCopy(result));menu.cost.set(probe.cost.get());menu.repairItemCountCost=probe.repairItemCountCost;
        }finally{calculatingAnvil=false;}
    }
    static boolean behind(net.minecraft.world.phys.Vec3 position,net.minecraft.world.phys.Vec3 view,net.minecraft.world.phys.Vec3 source){if(source==null)return false;var delta=source.subtract(position).normalize();return new net.minecraft.world.phys.Vec3(delta.x,0,delta.z).dot(view)<-.5;}
    @EventHandler(priority=EventPriority.HIGH,ignoreCancelled=true) public void damage(EntityDamageByEntityEvent event){
        if(!(event.getEntity() instanceof LivingEntity target)||!(event.getDamageSource().getCausingEntity() instanceof LivingEntity attacker))return;var weapon=attacker.getEquipment().getItemInMainHand();if(!knife(weapon))return;int level=weapon.getEnchantmentLevel(enchantment());if(level==0)return;
        var victim=((org.bukkit.craftbukkit.entity.CraftLivingEntity)target).getHandle();var source=event.getDamageSource().getSourceLocation();if(source==null||!behind(victim.position(),victim.getViewVector(1),new net.minecraft.world.phys.Vec3(source.getX(),source.getY(),source.getZ())))return;
        double damage=event.getDamage()*(1.2f+level*.2f);if(damage==event.getDamage())return;event.setDamage(damage);attacker.getWorld().playSound(attacker.getLocation(),Sound.ENTITY_PLAYER_ATTACK_CRIT,SoundCategory.BLOCKS,1,1);
    }
}
