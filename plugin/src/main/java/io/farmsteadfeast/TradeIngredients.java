package io.farmsteadfeast;

import net.minecraft.core.component.DataComponentExactPredicate;
import net.minecraft.core.component.DataComponents;
import net.minecraft.world.item.trading.ItemCost;
import org.bukkit.craftbukkit.entity.CraftAbstractVillager;
import org.bukkit.craftbukkit.inventory.CraftItemStack;
import org.bukkit.entity.Villager;
import org.bukkit.event.*;
import org.bukkit.event.inventory.InventoryOpenEvent;
import org.bukkit.inventory.MerchantInventory;
import java.util.List;
import java.util.Objects;

/** Old farmer offers must not depend on food components changed by an update. */
final class TradeIngredients implements Listener {
    private final FarmsteadFeast plugin;
    TradeIngredients(FarmsteadFeast plugin){this.plugin=plugin;}
    @EventHandler(priority=EventPriority.HIGHEST,ignoreCancelled=true) public void open(InventoryOpenEvent event){
        if(!(event.getInventory() instanceof MerchantInventory inventory)||!(inventory.getMerchant() instanceof Villager farmer)||farmer.getProfession()!=Villager.Profession.FARMER)return;
        for(var offer:((CraftAbstractVillager)farmer).getHandle().getOffers()){
            if(offer.getItemCostB().isPresent()||!offer.getResult().is(net.minecraft.world.item.Items.EMERALD))continue;
            var original=offer.getBaseCostA();
            for(String id:List.of("farmstead_feast:onion","farmstead_feast:cabbage","cnk:tomato","cnk:rice")){
                var crop=CraftItemStack.asNMSCopy(plugin.item(id));
                if(!original.is(crop.getItem())||!Objects.equals(original.get(DataComponents.ITEM_MODEL),crop.get(DataComponents.ITEM_MODEL)))continue;
                var components=DataComponentExactPredicate.someOf(crop.getComponents(),DataComponents.ITEM_MODEL,DataComponents.ITEM_NAME);
                offer.baseCostA=new ItemCost(offer.baseCostA.item(),offer.baseCostA.count(),components);break;
            }
        }
    }
}
