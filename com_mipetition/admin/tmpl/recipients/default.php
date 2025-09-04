<?php
\defined('_JEXEC') or die;

use Joomla\CMS\Language\Text;
?>
<table class="table">
    <thead>
        <tr>
            <th><?php echo Text::_('COM_MIPETITION_NAME'); ?></th>
            <th><?php echo Text::_('COM_MIPETITION_EMAIL'); ?></th>
            <th><?php echo Text::_('COM_MIPETITION_CHAMBER'); ?></th>
            <th><?php echo Text::_('COM_MIPETITION_DISTRICT'); ?></th>
        </tr>
    </thead>
    <tbody>
    <?php foreach ($this->items as $item) : ?>
        <tr>
            <td><?php echo htmlspecialchars($item->name); ?></td>
            <td><?php echo htmlspecialchars($item->email); ?></td>
            <td><?php echo htmlspecialchars($item->chamber); ?></td>
            <td><?php echo htmlspecialchars($item->district); ?></td>
        </tr>
    <?php endforeach; ?>
    </tbody>
</table>
