package io.farmsteadfeast;

import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.component.CustomData;
import org.bukkit.Material;
import org.bukkit.NamespacedKey;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.event.*;
import org.bukkit.event.inventory.PrepareSmithingEvent;
import org.bukkit.inventory.SmithingTransformRecipe;

/** Complete the canonical CNK upgrade in the native smithing result slot. */
final class KnifeSmithing implements Listener {
    private final FarmsteadFeast plugin;
    KnifeSmithing(FarmsteadFeast plugin){this.plugin=plugin;}
    @EventHandler(priority=EventPriority.HIGHEST) public void prepare(PrepareSmithingEvent event){
        var inventory=event.getInventory();var result=event.getResult();
        if(!(inventory.getRecipe() instanceof SmithingTransformRecipe recipe)||!recipe.getKey().equals(NamespacedKey.minecraft("netherite_sword_smithing"))||result==null||result.getType()!=Material.NETHERITE_SWORD||!plugin.isItem(inventory.getInputEquipment(),"cnk:diamond_knife"))return;
        var upgraded=CraftItemStack.asNMSCopy(result);var canonical=CraftItemStack.asNMSCopy(plugin.item("cnk:netherite_knife"));
        var lore=upgraded.get(DataComponents.LORE);
        var data=upgraded.getOrDefault(DataComponents.CUSTOM_DATA,CustomData.EMPTY).copyTag();
        data.getCompoundOrEmpty("cnk").remove("diamond");
        data.merge(canonical.getOrDefault(DataComponents.CUSTOM_DATA,CustomData.EMPTY).copyTag());
        upgraded.applyComponentsAndValidate(canonical.getComponentsPatch());
        if(lore!=null)upgraded.set(DataComponents.LORE,lore);
        upgraded.set(DataComponents.CUSTOM_DATA,CustomData.of(data));
        event.setResult(CraftItemStack.asBukkitCopy(upgraded));
    }
}
