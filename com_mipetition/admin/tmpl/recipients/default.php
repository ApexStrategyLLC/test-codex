<?php
\defined('_JEXEC') or die;

use Joomla\CMS\Language\Text;
use Joomla\CMS\Router\Route;
use Joomla\CMS\HTML\HTMLHelper;
?>
<form action="<?php echo Route::_('index.php?option=com_mipetition&view=recipients'); ?>" method="post" name="adminForm" id="adminForm">
    <table class="table table-striped">
        <thead>
            <tr>
                <th style="width:1%">
                    <?php echo HTMLHelper::_('grid.checkall'); ?>
                </th>
                <th><?php echo Text::_('COM_MIPETITION_NAME'); ?></th>
                <th><?php echo Text::_('COM_MIPETITION_EMAIL'); ?></th>
                <th><?php echo Text::_('COM_MIPETITION_CHAMBER'); ?></th>
                <th><?php echo Text::_('COM_MIPETITION_DISTRICT'); ?></th>
                <th style="width:1%">ID</th>
            </tr>
        </thead>
        <tbody>
        <?php foreach ($this->items as $i => $item) : ?>
            <tr>
                <td>
                    <?php echo HTMLHelper::_('grid.id', $i, $item->id); ?>
                </td>
                <td>
                    <a href="<?php echo Route::_('index.php?option=com_mipetition&task=recipient.edit&id=' . (int) $item->id); ?>">
                        <?php echo htmlspecialchars($item->name); ?>
                    </a>
                </td>
                <td><?php echo htmlspecialchars($item->email); ?></td>
                <td><?php echo htmlspecialchars($item->chamber); ?></td>
                <td><?php echo htmlspecialchars($item->district); ?></td>
                <td><?php echo (int) $item->id; ?></td>
            </tr>
        <?php endforeach; ?>
        </tbody>
    </table>
    
    <input type="hidden" name="task" value="" />
    <input type="hidden" name="boxchecked" value="0" />
    <?php echo HTMLHelper::_('form.token'); ?>
</form>
