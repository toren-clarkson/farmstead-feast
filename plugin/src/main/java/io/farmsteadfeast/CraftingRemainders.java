package io.farmsteadfeast;

import java.lang.reflect.Field;
import java.util.List;
import net.minecraft.core.NonNullList;
import net.minecraft.core.component.DataComponents;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.world.item.ItemStack;
import net.minecraft.world.item.ItemStackTemplate;
import net.minecraft.world.item.crafting.*;
import org.bukkit.Bukkit;
import org.bukkit.NamespacedKey;
import org.bukkit.craftbukkit.CraftServer;

/** Use native remaining-item handling, including automated/shift crafting. */
final class CraftingRemainders {
    private CraftingRemainders() {}
    @SuppressWarnings("unchecked")
    private static <T> T field(Object value,Class<?> owner,String name) {
        try {Field field=owner.getDeclaredField(name);field.setAccessible(true);return (T)field.get(value);}
        catch(ReflectiveOperationException error){throw new IllegalStateException("Incompatible Paper 26.3 recipe fields",error);}
    }
    static void install(NamespacedKey id,boolean keepWater) {
        var manager=((CraftServer)Bukkit.getServer()).getServer().getRecipeManager();
        ResourceKey<Recipe<?>> key=ResourceKey.create(Registries.RECIPE,Identifier.parse(id.toString()));
        var original=manager.byKey(key).orElseThrow().value();
        Recipe<?> replacement;
        if(original instanceof ShapedRecipe shaped)replacement=new Shaped(shaped);
        else if(original instanceof ShapelessRecipe shapeless)replacement=new Shapeless(shapeless,keepWater);
        else return;
        manager.removeRecipe(key);
        manager.addRecipe(new RecipeHolder<>(key,replacement));
    }
    private static NonNullList<ItemStack> remaining(CraftingInput input,boolean keepWater) {
        NonNullList<ItemStack> result=CraftingRecipe.defaultCraftingReminder(input);
        for(int slot=0;slot<input.size();slot++) {
            if(keepWater&&input.getItem(slot).is(net.minecraft.world.item.Items.WATER_BUCKET)){result.set(slot,input.getItem(slot).copy());continue;}
            var remainder=input.getItem(slot).get(DataComponents.USE_REMAINDER);
            if(result.get(slot).isEmpty()&&remainder!=null)result.set(slot,remainder.convertInto().create());
        }
        return result;
    }
    private static final class Shaped extends ShapedRecipe {
        Shaped(ShapedRecipe value){super(field(value,NormalCraftingRecipe.class,"commonInfo"),field(value,NormalCraftingRecipe.class,"bookInfo"),field(value,ShapedRecipe.class,"pattern"),field(value,ShapedRecipe.class,"result"));}
        @Override public NonNullList<ItemStack> getRemainingItems(CraftingInput input){return remaining(input,false);}
    }
    private static final class Shapeless extends ShapelessRecipe {
        private final boolean keepWater;
        private final List<Ingredient> ingredients;
        Shapeless(ShapelessRecipe value,boolean keepWater){super(field(value,NormalCraftingRecipe.class,"commonInfo"),field(value,NormalCraftingRecipe.class,"bookInfo"),field(value,ShapelessRecipe.class,"result"),CraftingRemainders.<List<Ingredient>>field(value,ShapelessRecipe.class,"ingredients"));this.keepWater=keepWater;this.ingredients=field(value,ShapelessRecipe.class,"ingredients");}
        @Override public boolean matches(CraftingInput input,net.minecraft.world.level.Level level){
            if(!keepWater||!ingredients.get(1).test(new ItemStack(net.minecraft.world.item.Items.WATER_BUCKET)))return super.matches(input,level);
            if(input.ingredientCount()!=ingredients.size())return false;
            // Avoid registry-wide predicate scans for repeated bucket ingredients.
            int wheat=0;
            for(int slot=0;slot<input.size();slot++){
                var stack=input.getItem(slot);if(stack.isEmpty())continue;
                if(ingredients.getFirst().test(stack))wheat++;
                else if(!ingredients.get(1).test(stack))return false;
            }
            return wheat==1;
        }
        @Override public NonNullList<ItemStack> getRemainingItems(CraftingInput input){return remaining(input,keepWater);}
    }
}
